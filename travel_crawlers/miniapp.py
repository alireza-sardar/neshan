"""Small, authenticated catalog views for the Telegram UI; no crawl or raw export."""

import asyncio
import json
import time
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field

from travel_crawlers.catalog import DEFAULT_CATALOG, TourCatalog
from travel_crawlers.domain import (
    AccommodationOption,
    DepartureOption,
    Hotel,
    Offer,
    TourFilters,
    TourProduct,
    TourVariant,
    TransportOption,
)
from travel_crawlers.normalization import text_key
from travel_crawlers.service import (
    TourQueryService,
    departure_expired,
    effective_origins,
    offer_departures,
    offer_expired,
    offer_origins,
)


def exact_location_matches(location, query):
    if not location:
        return False
    values = [location.name, location.city, location.code, *location.aliases, *location.names_by_language.values()]
    return text_key(query) in {text_key(value) for value in values if value}


def origin_label(location):
    return next((v for v in [location.name, location.city, location.code,
                            *location.aliases, *location.names_by_language.values()] if v and text_key(v)), None)


class BrowseFilters(TourFilters):
    agency_id: Literal["tahagasht"] = "tahagasht"
    query: str | None = Field(default=None, max_length=200)
    origin: str | None = Field(default=None, max_length=100)
    destination: str | None = Field(default=None, max_length=100)
    hotel_name: str | None = Field(default=None, max_length=100)
    listing_scope: Literal["listed", "all", "unlisted"] = "listed"
    sort: Literal["title", "newest", "departure", "price_asc", "price_desc", "stars"] = "title"
    currency: Literal["IRR", "USD", "EUR"] | None = None
    price_min: Decimal | None = Field(default=None, ge=0, le=Decimal(1000000000000000))
    price_max: Decimal | None = Field(default=None, ge=0, le=Decimal(1000000000000000))
    limit: int = Field(default=20, ge=1, le=50)
    offset: int = Field(default=0, ge=0, le=100000)


LISTING_MAX_AGE_SECONDS = 24 * 60 * 60


def current_bundle(bundle, now=None):
    """Only fresh, positive listing evidence can admit a tour to this app."""
    p = bundle.product
    if p.currently_offered is not True or not p.listing_checked_at or not p.current_listing_urls:
        return False
    try:
        checked = datetime.fromisoformat(p.listing_checked_at)
        if checked.tzinfo is None:
            return False
        age = ((now or datetime.now(timezone.utc)) - checked).total_seconds()
    except ValueError:
        return False
    if not 0 <= age <= LISTING_MAX_AGE_SECONDS:
        return False
    if bundle.departures and all(departure_expired(d) for d in bundle.departures):
        return False
    return any(o.availability_status not in {"sold_out", "expired"} and not offer_expired(o, bundle)
               and "excluded_by_source_page" not in o.quality_flags for o in bundle.offers)


def clean_entity(value):
    """Do not load raw vendor payloads into the UI's cached domain objects."""
    return {k: v for k, v in value.items() if k != "extra_attributes"}


def public_data(value):
    """Retain structured facts and associations, excluding archive internals."""
    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json", exclude_none=True)
    if isinstance(value, list):
        return [public_data(v) for v in value]
    if isinstance(value, dict):
        private = {"extra_attributes", "source_ids", "source_tour_id", "source_departure_id", "source_hotel_id",
                   "extraction_version", "record_version", "schema_version", "quality_flags", "quantity_constraints"}
        return {k: public_data(v) for k, v in value.items() if k not in private and v is not None}
    return value


def source_link(bundle):
    """Keep direct tour URLs distinct from the published listing/search pages."""
    def valid(value):
        if not isinstance(value, str):
            return False
        try:
            parsed = urlsplit(value)
            return parsed.scheme in {"https", "http"} and bool(parsed.hostname) and not parsed.username and not parsed.password
        except ValueError:
            return False
    product = bundle.product
    if valid(product.canonical_url):
        return product.canonical_url, "detail"
    candidates = list(dict.fromkeys([*(product.current_listing_urls or product.source_urls), *[o.booking_url for o in bundle.offers]]))
    candidates = [value for value in candidates if valid(value)]
    # Prefer an observed destination/hotel listing over a broad /tours listing.
    candidates.sort(key=lambda value: urlsplit(value).path.rstrip("/") in {"/tours", "/tours/outboard-tours"})
    return (candidates[0], "listing") if candidates else (None, None)


def published_prices(offers):
    """Comparable adult double-room rates, keeping mixed currencies separate."""
    prices = []
    for offer in offers:
        for line in offer.price_lines:
            if line.traveler_category != "adult" or line.room_occupancy != 2 or line.charge_basis != "per_person":
                continue
            amounts, complete = {}, bool(line.components)
            for part in line.components:
                if part.included_in_displayed_total or part.mandatory is False:
                    continue
                if (part.amount_status != "known" or part.amount_decimal is None or not part.currency_code
                        or part.component_type == "discount" or part.charge_basis not in ("per_person", "unknown")):
                    complete = False
                    continue
                code = part.currency_code
                amounts[code] = amounts.get(code, Decimal(0)) + Decimal(part.amount_decimal)
            # Separate compulsory booking/group fees cannot be inferred here.
            if any(p.mandatory is not False and not p.included_in_displayed_total for p in offer.price_components):
                complete = False
            if amounts:
                prices.append({"offer_id": offer.id, "components": {c: format(v, "f") for c, v in amounts.items()},
                               "components_complete": complete, "price_kind": offer.price_kind,
                               "requires_confirmation": True, "label": line.original_label})
    return prices


def comparable_amount(prices, currency):
    amounts = [Decimal(p["components"][currency]) for p in prices
               if p["components_complete"] and set(p["components"]) == {currency}]
    return min(amounts) if amounts else None


def future_dates(bundle, offers, include_expired=False):
    specified = {key for offer in offers if offer.departure_scope == "specified" for key in offer.departure_ids}
    dates = {d.start.iso_date for d in bundle.departures
             if d.id in specified and d.start and d.start.iso_date
             and (include_expired or not departure_expired(d))}
    return sorted(dates)


class MiniAppTours:
    """Cache compact records; invalidate when the DB or its WAL changes."""

    def __init__(self, path=DEFAULT_CATALOG, *, quotes=None):
        self.path = Path(path)
        self.lock = asyncio.Lock()
        self.signature = None
        self.records = []
        self.metadata = {}
        self.quotes = quotes

    def _signature(self):
        values = []
        for path in (self.path, Path(str(self.path) + "-wal")):
            try:
                stat = path.stat()
                values.append((stat.st_ino, stat.st_size, stat.st_mtime_ns))
            except FileNotFoundError:
                values.append(None)
        if values[0] is None:
            raise FileNotFoundError("Tour catalog is unavailable")
        return (*values, int(time.time() // 60))

    def _load(self):
        records = []
        classes = {"product": TourProduct, "variants": TourVariant, "departures": DepartureOption,
                   "hotels": Hotel, "accommodation_options": AccommodationOption,
                   "transport_options": TransportOption, "offers": Offer}
        with TourCatalog(self.path, readonly=True) as catalog:
            for row in catalog.db.execute("SELECT bundle_json FROM products WHERE agency_id='tahagasht' ORDER BY title,id"):
                raw = json.loads(row[0])
                parts = {"product": TourProduct.model_validate(clean_entity(raw["product"]))}
                for key, cls in classes.items():
                    if key != "product":
                        parts[key] = [cls.model_validate(clean_entity(v)) for v in raw[key]]
                bundle = SimpleNamespace(**parts)
                bundle.search_text = text_key(" ".join([
                    bundle.product.title, bundle.product.summary or "", bundle.product.description or "",
                    *[h.name for h in bundle.hotels],
                    *[str(v) for l in [*bundle.product.origin_options, *bundle.product.destination_stops]
                      for v in [l.name or "", l.city or "", *l.aliases, *l.names_by_language.values()]],
                ]))
                records.append(bundle)
        current = [b for b in records if current_bundle(b)]
        metadata = {"agency": "طاهاگشت", "record_count": len(current),
                    "listed_count": len(current),
                    "observed_at": max((b.product.listing_checked_at or "" for b in current), default=None),
                    "origins": sorted({origin_label(l) for b in current
                                       for o in b.offers if o.availability_status not in {"sold_out", "expired"}
                                       and not offer_expired(o, b) and "excluded_by_source_page" not in o.quality_flags
                                       for l in offer_origins(o, b.product) if origin_label(l)}),
                    "destinations": sorted({l.name or l.city for b in current for l in b.product.destination_stops if l.name or l.city}),
                    "nights": sorted({v.duration.nights for b in current for v in [b.product, *b.variants] if v.duration.nights is not None}),
                    "meal_plans": sorted({s.meal_plan for b in current for a in b.accommodation_options for s in a.stay_items if s.meal_plan}),
                    "transport_modes": sorted({s.mode for b in current for t in b.transport_options for s in t.segments}),
                    "current_only": True, "availability_filter": "verified_published_availability", "listing_max_age_seconds": LISTING_MAX_AGE_SECONDS,
                    "currencies": ["IRR", "USD", "EUR"],
                    "quota_applies": False,
                    "availability_confirmed": False}
        return records, metadata

    async def ready(self):
        signature = self._signature()
        if signature != self.signature:
            async with self.lock:
                signature = self._signature()
                if signature != self.signature:
                    self.records, self.metadata = await asyncio.to_thread(self._load)
                    self.signature = signature

    def _matches(self, filters):
        # Legacy request parameters cannot reopen the archive in the Mini App.
        filters = filters.model_copy(update={"include_expired": False, "include_excluded": False})
        service = TourQueryService(None)
        rows = []
        for bundle in self.records:
            p = bundle.product
            if not current_bundle(bundle):
                continue
            if not filters.include_expired and bundle.departures and all(departure_expired(d) for d in bundle.departures):
                continue
            if filters.query and not all(token in bundle.search_text for token in text_key(filters.query).split()):
                continue
            if filters.destination and not any(exact_location_matches(l, filters.destination) for l in p.destination_stops):
                continue
            offers = [o for o in bundle.offers if o.availability_status not in {"sold_out", "expired"}
                      and service._offer_matches(o, bundle, filters, origin_matcher=exact_location_matches)]
            if filters.hotel_name:
                hotel_ids = {h.id for h in bundle.hotels if text_key(filters.hotel_name) in text_key(h.name)}
                choices = {a.id for a in bundle.accommodation_options if any(s.hotel_id in hotel_ids for s in a.stay_items)}
                offers = [o for o in offers if o.accommodation_option_id in choices]
            if not offers:
                continue
            currency = filters.currency or "IRR"
            if filters.currency or filters.price_min is not None or filters.price_max is not None:
                priced_offers = []
                for offer in offers:
                    value = comparable_amount(published_prices([offer]), currency)
                    if value is None:
                        continue
                    display_amount = value / 10 if currency == "IRR" else value
                    if filters.price_min is not None and display_amount < filters.price_min:
                        continue
                    if filters.price_max is not None and display_amount > filters.price_max:
                        continue
                    priced_offers.append(offer)
                offers = priced_offers
                if not offers:
                    continue
            prices = published_prices(offers)
            amount = comparable_amount(prices, currency)
            accommodation_ids = {o.accommodation_option_id for o in offers}
            hotel_ids = {s.hotel_id for a in bundle.accommodation_options if a.id in accommodation_ids for s in a.stay_items}
            hotels = [h for h in bundle.hotels if h.id in hotel_ids]
            hotels_bound = bool(hotel_ids)
            if not hotel_ids and not (filters.hotel_name or filters.hotel_stars_min or filters.meal_plan):
                hotels = bundle.hotels
            url, url_kind = source_link(bundle)
            dates = future_dates(bundle, offers, filters.include_expired)
            departure_labels = sorted({spec.original_text.strip()
                for departure in offer_departures(bundle, offers) if not departure_expired(departure)
                for spec in [departure.start, *departure.start_window] if spec and spec.original_text and spec.original_text.strip()})
            advertised_prices = []
            for offer in offers:
                amounts = {}
                for part in offer.price_components:
                    if part.amount_status == "known" and part.amount_decimal is not None and part.currency_code:
                        amounts[part.currency_code] = amounts.get(part.currency_code, Decimal(0)) + Decimal(part.amount_decimal)
                if amounts:
                    advertised_prices.append({"components": {code: format(value, "f") for code, value in amounts.items()},
                                              "price_kind": offer.price_kind})
            rows.append((bundle, offers, {"id": p.id, "title": p.title.strip() or p.summary or "", "url": url, "url_kind": url_kind,
                         "origins": list(dict.fromkeys(origin_label(l) for l in effective_origins(p, offers, filters.origin, exact_location_matches) if origin_label(l))),
                         "destinations": [l.name or l.city for l in p.destination_stops if l.name or l.city],
                         "route_order_known": p.route_order_known,
                         "return_destination": public_data(p.return_destination),
                         "duration": public_data(p.duration), "observed_at": p.observed_at,
                         "listing_checked_at": p.listing_checked_at,
                         "listing_visibility": p.listing_visibility,
                         "hotels": [{"name": h.name, "stars": h.star_rating} for h in hotels],
                         "hotels_bound_to_offers": hotels_bound, "offer_count": len(offers), "prices": prices[:8], "advertised_prices": advertised_prices[:8], "exact_departure_dates": dates, "departure_labels": departure_labels,
                         "date_needs_confirmation": not bool(dates), "requires_confirmation": True},
                         amount, max((h.star_rating or 0 for h in hotels), default=0)))
        if filters.sort in ("price_asc", "price_desc"):
            rows.sort(key=lambda r: (r[3] is None, (r[3] if filters.sort == "price_asc" else -r[3]) if r[3] is not None else 0, text_key(r[2]["title"])))
        elif filters.sort == "newest":
            rows.sort(key=lambda r: r[2]["observed_at"] or "", reverse=True)
        elif filters.sort == "departure":
            rows.sort(key=lambda r: ((r[2]["exact_departure_dates"] or ["9999"])[0], text_key(r[2]["title"])))
        elif filters.sort == "stars":
            rows.sort(key=lambda r: (-r[4], text_key(r[2]["title"])))
        else:
            rows.sort(key=lambda r: text_key(r[2]["title"]))
        return rows

    async def search(self, filters):
        await self.ready()
        if filters.price_min is not None and filters.price_max is not None and filters.price_min > filters.price_max:
            raise ValueError("Minimum price exceeds maximum price")
        rows = self._matches(filters)
        return {"total": len(rows), "offset": filters.offset, "limit": filters.limit,
                "results": [r[2] for r in rows[filters.offset:filters.offset + filters.limit]],
                "catalog": self.metadata, "as_of": datetime.now(timezone.utc).isoformat(),
                "price_basis": "published adult per-person double-room rate; confirmation required",
                "sort_currency": filters.currency or "IRR"}

    async def detail(self, tour_id, filters):
        await self.ready()
        filters = filters.model_copy(update={"offset": 0})
        bundle = next((b for b in self.records if b.product.id == tour_id), None)
        if bundle is None or not current_bundle(bundle):
            return None
        # Other filter alternatives remain inspectable within the requested origin.
        match = next((r for r in self._matches(filters) if r[0].product.id == tour_id), None)
        url, url_kind = source_link(bundle)
        offers = [o for o in bundle.offers if o.availability_status not in {"sold_out", "expired"}
                  and not offer_expired(o, bundle) and "excluded_by_source_page" not in o.quality_flags
                  and (not filters.origin or any(exact_location_matches(l, filters.origin) for l in offer_origins(o, bundle.product)))]
        if filters.origin and not offers:
            return None
        product = public_data(bundle.product)
        product["origin_options"] = public_data(effective_origins(bundle.product, offers, filters.origin, exact_location_matches))
        variant_ids = {o.variant_id for o in offers}
        accommodation_ids = {o.accommodation_option_id for o in offers}
        transport_ids = {o.transport_option_id for o in offers}
        accommodations = [a for a in bundle.accommodation_options if not filters.origin or a.id in accommodation_ids]
        hotel_ids = {s.hotel_id for a in accommodations for s in a.stay_items}
        departures = offer_departures(bundle, offers) if filters.origin else bundle.departures
        return {"source_link": {"url": url, "kind": url_kind},
                "product": product, "variants": public_data([v for v in bundle.variants if not filters.origin or v.id in variant_ids]),
                "departures": public_data([d for d in departures if not departure_expired(d)]),
                "hotels": public_data([h for h in bundle.hotels if not filters.origin or h.id in hotel_ids]),
                "accommodation_options": public_data(accommodations),
                "transport_options": public_data([t for t in bundle.transport_options if not filters.origin or t.id in transport_ids]),
                "offers": public_data(offers),
                "matching_offer_ids": [o.id for o in match[1]] if match else [],
                "live_quote": self.quotes.describe(tour_id) if self.quotes else {"supported":False,"reason":"live_quote_service_unavailable"},
                "requires_confirmation": True}

    async def quote(self, request):
        await self.ready()
        bundle = next((b for b in self.records if b.product.id == request.tour_id),None)
        if not bundle or not current_bundle(bundle):
            return None
        if not self.quotes:
            raise ValueError('Live quotation unavailable')
        result = await self.quotes.quote(request)
        # Quote facts have a separate explicit whitelist from archive extra_attributes.
        for offer in result['quote']['offers']:
            live = offer.get('extra_attributes',{}).get('live',{})
            public = public_data(offer)
            offer.clear();offer.update(public,live_details=live)
        return result

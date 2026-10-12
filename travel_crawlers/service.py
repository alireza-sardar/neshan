"""Provider-independent search, evidence access and conservative party pricing."""

from datetime import date, datetime, timezone
from decimal import Decimal

from travel_crawlers.catalog import TourCatalog, canonical_json, content_hash
from travel_crawlers.core.serialization import utc
from travel_crawlers.domain import Party, QuoteRequest, TourFilters
from travel_crawlers.normalization import stable_id, text_key


def decimal_text(value):
    return format(value, "f")


def location_matches(location, query):
    if not location:
        return False
    text = " ".join(str(x) for x in [location.name, location.city, location.code, location.country_name,
                                      *location.aliases, *location.names_by_language.values()] if x)
    return text_key(query) in text_key(text)


def offer_origins(offer, product):
    """Owned origin identities take precedence; never infer them from a flight."""
    origin = offer.origin
    if origin and any(text_key(v) for v in [origin.name, origin.city, origin.code,
                                          *origin.aliases, *origin.names_by_language.values()] if v):
        return [origin]
    return product.origin_options


def effective_origins(product, offers, query=None, matcher=location_matches):
    origins, seen = [], set()
    for offer in offers:
        for origin in offer_origins(offer, product):
            if query and not matcher(origin, query):
                continue
            key = tuple(text_key(value or '') for value in [origin.name, origin.city, origin.code,
                         *sorted(origin.aliases), *sorted(origin.names_by_language.values())])
            if key not in seen:
                seen.add(key)
                origins.append(origin)
    return origins


def offer_departures(bundle, offers):
    """Only explicitly associated schedules can describe selected offers."""
    specified = {key for offer in offers if offer.departure_scope == 'specified' for key in offer.departure_ids}
    all_dates = any(offer.departure_scope == 'all' for offer in offers)
    return [d for d in bundle.departures if all_dates or d.id in specified]


def departure_expired(departure, today=None):
    today = today or datetime.now(timezone.utc).date()
    if departure.start and departure.start.iso_date:
        return date.fromisoformat(departure.start.iso_date) < today
    dates = [d.iso_date for d in departure.start_window if d.iso_date]
    return bool(dates) and max(dates) < today.isoformat()


def offer_expired(offer, bundle):
    if offer.availability_status == "expired":
        return True
    if offer.valid_until:
        try:
            expires = datetime.fromisoformat(offer.valid_until.replace("Z", "+00:00"))
            return expires.date() < datetime.now(timezone.utc).date()
        except ValueError:
            return True
    if offer.departure_scope == "specified" and offer.departure_ids:
        departures = [d for d in bundle.departures if d.id in offer.departure_ids]
        return bool(departures) and all(departure_expired(d) for d in departures)
    return False


def applicable_line(line, traveler, party):
    if line.traveler_category != traveler.category:
        return False
    if traveler.price_line_id and traveler.price_line_id != line.id:
        return False
    if line.room_occupancy is not None and line.room_occupancy != party.room_occupancy:
        return False
    if line.bed_requirement != "unknown" and line.bed_requirement != traveler.bed_requirement:
        return False
    if traveler.category in ("child", "infant") and (traveler.age is None or line.age_min is None or line.age_max is None):
        return False
    if line.age_min is not None:
        if traveler.age is None or traveler.age < line.age_min:
            return False
        if traveler.age == line.age_min and line.age_min_inclusive is not True:
            return False
    if line.age_max is not None:
        if traveler.age is None or traveler.age > line.age_max:
            return False
        if traveler.age == line.age_max and line.age_max_inclusive is not True:
            return False
    return True


def price_party(offer, party: Party):
    totals = {}
    missing, warnings, breakdown = [], [], []
    counted = set()
    if party.rooms:
        missing.append("Explicit multi-room allocation requires a provider quote; automatic allocation is not assumed")
    for traveler in party.travelers:
        candidates = [line for line in offer.price_lines if applicable_line(line, traveler, party)]
        if len(candidates) != 1:
            missing.append(f"{traveler.id}: {'ambiguous' if candidates else 'missing'} rate for age, bed and room occupancy")
            continue
        line = candidates[0]
        if line.charge_basis != "per_person":
            missing.append(f"{traveler.id}: unsupported automatic charge basis {line.charge_basis}")
            continue
        if line.room_occupancy and line.traveler_category == "adult":
            adults = sum(t.category == "adult" and t.bed_requirement != "extra_bed" for t in party.travelers)
            if adults != line.room_occupancy:
                missing.append(f"{traveler.id}: room-sharing requirement needs explicit allocation")
                continue
        if not line.components:
            missing.append(f"{traveler.id}: rate has no monetary components")
        items = []
        for component in line.components:
            counted.add(component.id)
            if component.amount_status != "known" or component.amount_decimal is None or not component.currency_code:
                missing.append(f"{traveler.id}: {component.id} is {component.amount_status}")
                continue
            if component.component_type == "discount":
                missing.append(f"{traveler.id}: discount applicability must be confirmed")
                continue
            if component.included_in_displayed_total:
                continue
            if component.charge_basis not in ("per_person", "unknown"):
                missing.append(f"{traveler.id}: component charge basis needs confirmation")
                continue
            currency = component.currency_code
            value = Decimal(component.amount_decimal)
            totals[currency] = totals.get(currency, Decimal(0)) + value
            items.append({"component_id": component.id, "currency": currency, "amount": decimal_text(value)})
        if line.discount_ids:
            missing.append(f"{traveler.id}: referenced discounts are not automatically applied")
        breakdown.append({"traveler_id": traveler.id, "price_line_id": line.id, "components": items,
                          "source_ids": line.source_ids})
    # Offer-level components are separate from per-traveler rates, never the card's
    # unspecified advertised amount interpreted as an additional fee.
    for component in offer.price_components:
        if component.id in counted or component.included_in_displayed_total is True or component.mandatory is False:
            continue
        if component.charge_basis not in ("per_booking", "per_group"):
            missing.append(f"Offer component {component.id} has unspecified party context")
            continue
        if component.amount_status != "known" or component.amount_decimal is None or not component.currency_code:
            missing.append(f"Offer component {component.id} is unpriced")
            continue
        currency = component.currency_code
        totals[currency] = totals.get(currency, Decimal(0)) + Decimal(component.amount_decimal)
    if offer.price_kind in ("from", "range", "indicative", "quote_required", "unknown"):
        warnings.append("Advertised price is not a confirmed quote for this party and departure")
    if offer.requires_confirmation:
        warnings.append("Agency confirmation is required")
    if offer.availability_status == "unknown":
        warnings.append("Availability has not been verified")
    if offer.price_completeness != "complete":
        warnings.append("Coverage of mandatory costs has not been confirmed")
    complete = (not missing and bool(breakdown) and offer.price_kind == "exact"
                and offer.price_completeness == "complete" and not offer.requires_confirmation)
    return {"offer_id": offer.id, "status": "complete" if complete else "partial" if missing and totals else "needs_quote" if missing else "indicative",
            "complete_total": {k: decimal_text(v) for k, v in totals.items()} if complete else None,
            "published_components_total": {k: decimal_text(v) for k, v in totals.items()},
            "missing_information": list(dict.fromkeys(missing)), "warnings": warnings,
            "breakdown": breakdown, "requires_confirmation": offer.requires_confirmation,
            "price_observed_at": offer.price_observed_at, "availability_status": offer.availability_status,
            "source_ids": offer.source_ids}


class TourQueryService:
    def __init__(self, catalog: TourCatalog):
        self.catalog = catalog

    def get_tour(self, tour_id):
        return self.catalog.get_tour(tour_id)

    def get_evidence(self, entity_id, field_path=None):
        return self.catalog.get_evidence(entity_id, field_path)

    def get_offers(self, tour_id, constraints=None):
        bundle = self.get_tour(tour_id)
        if not bundle:
            return []
        filters = constraints or TourFilters(include_expired=True, include_excluded=True)
        return [o for o in bundle.offers if self._offer_matches(o, bundle, filters)]

    def _offer_matches(self, offer, bundle, filters, *, origin_matcher=location_matches):
        if not filters.include_excluded and "excluded_by_source_page" in offer.quality_flags:
            return False
        if not filters.include_expired and offer_expired(offer, bundle):
            return False
        if filters.origin and not any(origin_matcher(l, filters.origin) for l in offer_origins(offer, bundle.product)):
            return False
        if filters.start_date:
            applicable = [d for d in bundle.departures if d.id in offer.departure_ids]
            # Unknown applicability and imprecise schedules do not become exact matches.
            if offer.departure_scope != "specified" or not any(d.start and d.start.iso_date == filters.start_date for d in applicable):
                return False
        if filters.hotel_stars_min is not None or filters.meal_plan:
            choices = [a for a in bundle.accommodation_options if a.id == offer.accommodation_option_id]
            if not choices:
                return False
            stays = [s for a in choices for s in a.stay_items]
            hotels = {h.id: h for h in bundle.hotels}
            if filters.hotel_stars_min is not None and (not stays or any(hotels[s.hotel_id].star_rating is None or hotels[s.hotel_id].star_rating < filters.hotel_stars_min for s in stays)):
                return False
            if filters.meal_plan and (not stays or any(text_key(s.meal_plan) != text_key(filters.meal_plan) for s in stays)):
                return False
        if filters.transport_mode:
            options = [t for t in bundle.transport_options if t.id == offer.transport_option_id]
            if not any(s.mode == filters.transport_mode for t in options for s in t.segments):
                return False
        if filters.nights is not None:
            variant = next((v for v in bundle.variants if v.id == offer.variant_id), None)
            nights = variant.duration.nights if variant and variant.duration.nights is not None else bundle.product.duration.nights
            if nights != filters.nights:
                # Stay duration is authoritative for this accommodation, not another option.
                options = [a for a in bundle.accommodation_options if a.id == offer.accommodation_option_id]
                stay_nights = [s.nights for a in options for s in a.stay_items]
                if not stay_nights or any(n is None for n in stay_nights) or sum(stay_nights) != filters.nights:
                    return False
        return True

    def search_tours(self, filters=None):
        filters = filters or TourFilters()
        where, args = "1=1", []
        if filters.agency_id:
            where += " AND agency_id=?"
            args.append(filters.agency_id)
        results = []
        for row in self.catalog.db.execute("SELECT id,bundle_json FROM products WHERE " + where + " ORDER BY agency_id,title,id", args):
            from travel_crawlers.domain import NormalizedTourBundle
            bundle = NormalizedTourBundle.model_validate_json(row["bundle_json"])
            product = bundle.product
            if not filters.include_excluded and product.listing_visibility == "excluded":
                continue
            if not filters.include_expired and bundle.departures and all(departure_expired(d) for d in bundle.departures):
                continue
            if filters.query and not all(token in text_key(row["bundle_json"]) for token in text_key(filters.query).split()):
                continue
            if filters.destination and not any(location_matches(l, filters.destination) for l in product.destination_stops):
                continue
            offers = [o for o in bundle.offers if self._offer_matches(o, bundle, filters)]
            if not offers:
                continue
            results.append({"tour_id": product.id, "agency_id": product.agency_id, "title": product.title,
                            "url": product.canonical_url, "origins": [l.model_dump(mode="json") for l in effective_origins(product, offers, filters.origin)],
                            "destinations": [l.model_dump(mode="json") for l in product.destination_stops],
                            "duration": product.duration.model_dump(mode="json"),
                            "departure_options": [d.model_dump(mode="json") for d in offer_departures(bundle, offers)
                                                  if filters.include_expired or not departure_expired(d)],
                            "matching_offer_ids": [o.id for o in offers], "offer_count": len(offers),
                            "listing_visibility": product.listing_visibility, "quality_flags": product.quality_flags,
                            "observed_at": product.observed_at, "requires_confirmation": any(o.requires_confirmation for o in offers)})
        return {"schema_version": "1.0", "total": len(results), "offset": filters.offset, "limit": filters.limit,
                "results": results[filters.offset:filters.offset + filters.limit],
                "coverage": "Saved normalized catalog; unknown dates/choices do not satisfy exact filters"}

    def compare_offers(self, offer_ids, party, *, include_expired=False):
        if not isinstance(party, Party):
            party = Party.model_validate(party)
        results = []
        for offer_id in offer_ids:
            row = self.catalog.db.execute("SELECT tour_id FROM offers WHERE id=?", (offer_id,)).fetchone()
            if not row:
                results.append({"offer_id": offer_id, "status": "not_found"})
                continue
            bundle = self.get_tour(row["tour_id"])
            offer = next(o for o in bundle.offers if o.id == offer_id)
            result = price_party(offer, party)
            if offer_expired(offer, bundle) and not include_expired:
                result.update(status="expired", complete_total=None)
                result["warnings"].append("The offer's specified departure has passed")
            result.update(tour_id=bundle.product.id, agency_id=bundle.agency.id,
                          accommodation_option_id=offer.accommodation_option_id,
                          transport_option_id=offer.transport_option_id, departure_ids=offer.departure_ids)
            results.append(result)
        return {"schema_version": "1.0", "party": party.model_dump(mode="json"), "comparisons": results,
                "currency_conversion": "not_performed", "ranking": "not_assumed_for_incomparable_or_partial_prices"}

    async def request_quote(self, agency_id, request, **provider_options):
        from travel_crawlers.registry import create_crawler
        request = request if isinstance(request, QuoteRequest) else QuoteRequest.model_validate(request)
        if request.agency_id != agency_id:
            raise ValueError("Request agency does not match selected provider")
        bundle = self.get_tour(request.tour_id)
        if not bundle or bundle.agency.id != agency_id:
            raise ValueError("Tour does not belong to selected agency")
        result = await create_crawler(agency_id, **provider_options).quote(request)
        if any(o.agency_id != agency_id or o.tour_id != request.tour_id for o in result.offers):
            raise ValueError("Provider returned a quote for another agency or tour")
        fingerprint = content_hash(request.model_dump(mode="json"))
        result.request = request
        result.request_fingerprint = fingerprint
        result.observed_at = result.observed_at or utc()
        result.quote_id = result.quote_id or stable_id(agency_id, "quote", fingerprint, result.observed_at)
        with self.catalog.db:
            self.catalog.db.execute("INSERT INTO quotes VALUES(?,?,?,?,?)", (
                result.quote_id, agency_id, fingerprint, result.observed_at, canonical_json(result.model_dump(mode="json"))))
        return result

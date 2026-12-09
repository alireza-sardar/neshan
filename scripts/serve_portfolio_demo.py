"""Run the real Mini App with fictional data and temporary loopback state."""

import argparse
import asyncio
import hashlib
import secrets
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from aiohttp import web

from telegram_app import APP_STATE, ROOT, create_app
from travel_crawlers.catalog import TourCatalog, content_hash
from travel_crawlers.domain import (
    AccommodationOption,
    AgencyIdentity,
    DateSpec,
    DepartureOption,
    Duration,
    Hotel,
    ItineraryItem,
    Location,
    MoneyComponent,
    NormalizedTourBundle,
    Offer,
    PriceLine,
    RoomOption,
    SourceObservation,
    StayItem,
    TourProduct,
    TransportOption,
    TransportSegment,
)
from travel_crawlers.search_projection import rebuild

TELEGRAM_SCRIPT = '<script src="https://telegram.org/js/telegram-web-app.js?64" defer></script>'


def date_spec(day):
    return DateSpec(iso_date=day.isoformat(), original_calendar="gregorian",
                    year_known=True, precision="day")


def sample_tour(agency_id, agency_name, now):
    package = agency_id == "tahagasht"
    tour_id = f"{agency_id}:portfolio"
    url = f"https://example.invalid/{agency_id}"
    observed = now.isoformat()
    origin = Location(name="تهران", city="تهران", country_code="IR",
                      address=None if package else "میدان نمونه، تهران")
    stop = (Location(name="دبی", city="Dubai", country_code="AE") if package
            else Location(name="کاشان", city="کاشان", country_code="IR"))
    nights = 4 if package else 1
    duration = Duration(days=nights + 1, nights=nights)
    attrs = dict(agency_id=agency_id, observed_at=observed, source_ids=[tour_id + ":source"])
    product = TourProduct(
        id=tour_id, title="تور دبی · ۴ شب" if package else "تور گروهی کاشان",
        summary="نمونهٔ آموزشی با تاریخ و قیمت فرضی", canonical_url=url,
        origin_options=[origin], destination_stops=[stop], route_order_known=True,
        duration=duration, group_or_private="unknown" if package else "group",
        guided=not package, publication_status="listed", listing_visibility="visible",
        currently_offered=True, listing_checked_at=observed, current_listing_urls=[url],
        itinerary=[] if package else [
            ItineraryItem(sequence=1, day_number=1, title="تهران به کاشان",
                          description="حرکت از محل گردهمایی و گشت در بافت تاریخی کاشان."),
            ItineraryItem(sequence=2, day_number=2, title="بازگشت به تهران",
                          description="بازدید صبحگاهی و بازگشت گروه به تهران."),
        ],
        **attrs,
    )
    transport = TransportOption(
        id=tour_id + ":transport", tour_id=tour_id, included_in_package=True,
        segments=[TransportSegment(id=tour_id + ":outbound", sequence=1,
                                   direction="outbound", mode="flight" if package else "bus",
                                   origin=origin, destination=stop)],
        **attrs,
    )
    sample = {"synthetic": True, "title": product.title}
    bundle = NormalizedTourBundle(
        agency=AgencyIdentity(id=agency_id, slug=agency_id, name=agency_name, website_url=url),
        product=product, transport_options=[transport],
        sources=[SourceObservation(id=attrs["source_ids"][0], agency_id=agency_id,
                                   source_url=url, observed_at=observed, source_type="archive",
                                   raw_payload=sample, content_hash=content_hash(sample))],
    )
    hotel_names = ("هتل نمونهٔ آفتاب", "هتل نمونهٔ دریا") if package else ("اقامتگاه نمونه",)
    for i, hotel_name in enumerate(hotel_names, 1):
        key = f"{tour_id}:{i}"
        start = now.date() + timedelta(days=i * 7)
        departure = DepartureOption(
            id=key + ":date", tour_id=tour_id, schedule_type="fixed",
            start=date_spec(start), end=date_spec(start + timedelta(days=nights)),
            duration=duration, availability_status="available", **attrs,
        )
        hotel = Hotel(id=key + ":hotel", name=hotel_name, location=stop,
                      star_rating=(3 + i) if package else None, **attrs)
        stay = AccommodationOption(
            id=key + ":stay", tour_id=tour_id, selection_mode="fixed",
            stay_items=[StayItem(hotel_id=hotel.id, nights=nights, meal_plan="BB",
                                room_options=[RoomOption(id=key + ":room", name="اتاق دو تخته")])],
            **attrs,
        )
        amount = (250_000_000 + i * 50_000_000) if package else 48_000_000
        rate = PriceLine(
            id=key + ":rate", offer_id=key + ":offer", traveler_category="adult",
            room_occupancy=2, charge_basis="per_person", original_label="هر نفر در اتاق دو تخته",
            components=[MoneyComponent(id=key + ":price", amount_decimal=str(amount),
                                       currency_code="IRR", amount_status="known",
                                       component_type="package", charge_basis="per_person",
                                       mandatory=True, included_in_displayed_total=True)],
        )
        offer = Offer(id=rate.offer_id, tour_id=tour_id, origin=origin,
                      departure_scope="specified", departure_ids=[departure.id],
                      accommodation_option_id=stay.id, transport_option_id=transport.id,
                      availability_status="available", price_kind="exact", price_completeness="complete",
                      price_lines=[rate], price_observed_at=observed, **attrs)
        bundle.departures.append(departure)
        bundle.hotels.append(hotel)
        bundle.accommodation_options.append(stay)
        bundle.offers.append(offer)
    return NormalizedTourBundle.model_validate(bundle.model_dump())


async def sample_maps_search(*, query, progress, **_options):
    locations = []
    for i, (name, area, latitude, longitude, rating, votes) in enumerate([
        ("کافهٔ نمونهٔ آبان", "تجریش", 35.80, 51.43, 4.7, 120),
        ("کافهٔ نمونهٔ سرو", "هفت‌تیر", 35.72, 51.43, 4.3, 72),
        ("کافهٔ نمونهٔ نارون", "ونک", 35.76, 51.41, 4.5, 94),
    ], 1):
        locations.append({
            "id": f"portfolio-cafe-{i}",
            "title": name, "address": f"تهران، {area}، نشانی نمونه",
            "categories": ["کافه"], "latitude": latitude, "longitude": longitude,
            "rating": rating, "vote_count": votes,
            "opening_hours": [{"day": "Saturday", "hours": ["09:00–21:00"]}],
            "reviews": [{"author_name": "بازدیدکنندهٔ نمونه",
                         "original_text": "فضای آرام برای یک قرار کوتاه.", "rating": 5}],
            "query_relevance": {"status": "direct_evidence"},
        })
    match = any(term in query.casefold() for term in ("کافه", "cafe", "café"))
    if not match:
        locations = []
    for phase in ("discovery", "enrichment"):
        progress({"phase": phase, "locations": len(locations), "actions": 0})
        await asyncio.sleep(0.25)
    return {"provider": "google_maps", "query": query, "locations": locations,
            "count": len(locations), "coverage": {"exhaustive": False}, "status": "complete"}


class NoQuotes:
    async def close(self):
        pass


def create_demo_app(state_dir):
    catalog_path = state_dir / "demo.sqlite3"
    with TourCatalog(catalog_path) as catalog:
        now = datetime.now(timezone.utc)
        for agency, name in (("tahagasht", "طاهاگشت"), ("dalahoo", "دالاهو")):
            catalog.save_bundle(sample_tour(agency, name, now))
        if rebuild(catalog) != 2:
            raise RuntimeError("Could not index both sample tours")

    session, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(24)
    raw_index = (ROOT / "telegram_web/index.html").read_text(encoding="utf-8")
    notice = "نسخهٔ نمایشی · همهٔ مکان‌ها، تاریخ‌ها و قیمت‌ها فرضی هستند"
    index = raw_index.replace(TELEGRAM_SCRIPT, "").replace(
        "<main>", f'<main>\n<p class="notice" role="note">{notice}</p>', 1)

    @web.middleware
    async def demo_boundary(request, handler):
        if (request.remote not in {"127.0.0.1", "::1"}
                or request.host.split(":", 1)[0] not in {"localhost", "127.0.0.1"}):
            raise web.HTTPForbidden()
        if request.path == "/api/session" or request.path.endswith("/quote"):
            raise web.HTTPNotFound()
        if request.method == "GET" and request.path == "/":
            response = web.Response(text=index, content_type="text/html")
            response.set_cookie("mini_session", session, httponly=True, samesite="Strict")
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                "connect-src 'self'; frame-ancestors 'none'"
            )
            return response
        return await handler(request)

    app = create_app(token="portfolio-demo-only", state_dir=state_dir,
                     catalog_db=catalog_path, searcher=sample_maps_search, secure_cookies=False,
                     bot_enabled=False, tours_v2_enabled=True, tour_quote_service=NoQuotes())
    jobs = app[APP_STATE]["jobs"]
    jobs.db.execute("INSERT INTO sessions(hash,user_id,name,csrf,expires) VALUES(?,?,?,?,?)",
                    (hashlib.sha256(session.encode()).hexdigest(), -1, "Portfolio demo", csrf,
                     time.time() + 12 * 3600))
    jobs.db.commit()
    app.middlewares.insert(0, demo_boundary)
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default=8798, type=int)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="neshan-portfolio-") as folder:
        web.run_app(create_demo_app(Path(folder)), host="127.0.0.1",
                    port=args.port, access_log=None)


if __name__ == "__main__":
    main()

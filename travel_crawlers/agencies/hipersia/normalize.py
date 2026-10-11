"""Conservative source-to-domain mapping, with explicit unknowns and evidence."""

import re

import jdatetime

from travel_crawlers.catalog import content_hash
from travel_crawlers.domain import (
    AccommodationOption, DateSpec, DepartureOption, Evidence, Hotel, ItineraryItem,
    Location, NormalizedTourBundle, Offer, Policies, PriceLine, Service,
    SourceObservation, StayItem, TourProduct, TransportOption, TransportSegment,
)
from travel_crawlers.normalization import DIGITS, money_component, parse_dates, parse_duration, stable_id, text_key

from .config import IDENTITY, SLUG

VERSION = "hipersia-public-v2"
ORDINALS = ["اول", "دوم", "سوم", "چهارم", "پنجم", "ششم", "هفتم", "هشتم", "نهم", "دهم",
            "یازدهم", "دوازدهم", "سیزدهم", "چهاردهم", "پانزدهم", "شانزدهم", "هفدهم", "هجدهم", "نوزدهم", "بیستم"]
DAY = re.compile(r"(?m)^روز\s+(" + "|".join(ORDINALS) + r"|\d+)(?:\s*\(([^)]+)\))?\s*[:：]\s*")


def date_value(text):
    normalized = text.translate(DIGITS)
    m = re.search(r"(?<!\d)(1[34]\d{2})[/.-](\d{1,2})[/.-](\d{1,2})(?!\d)", normalized)
    if not m:
        return parse_dates(text)
    year, month, day = map(int, m.groups())
    try:
        iso = jdatetime.date(year, month, day).togregorian().isoformat()
        return "fixed", [DateSpec(original_text=text, original_calendar="jalali", original_year=year,
                                  original_month=month, original_day=day, precision="day", year_known=True,
                                  iso_date=iso, conversion_method="jdatetime.togregorian", value_status="derived")]
    except ValueError:
        return "unknown", [DateSpec(original_text=text, original_calendar="jalali", value_status="ambiguous")]


def labeled(text, labels):
    for line in text.splitlines():
        for label in labels:
            m = re.match(r"\s*" + re.escape(label) + r"\s*[:：]\s*(.*)", line.replace("\u200b", ""))
            if m and m[1]:
                return m[1]
    return None


def subsection(text, start, end):
    m = re.search(r"(?m)^" + start + r"[^\n]*\n", text)
    if not m:
        return ""
    rest = text[m.end():]
    stop = re.search(r"(?m)^(?:" + end + r")[^\n]*(?:\n|$)", rest)
    return rest[:stop.start()].strip() if stop else rest.strip()


def program(text):
    body = subsection(text, "برنامه سفر", "سایر خدمات|خدمات تور|نکات|توجه داشته باشید")
    if not body:
        return [], []
    matches = list(DAY.finditer(body.translate(DIGITS)))
    entries, stops = [], []
    if not matches:
        return [ItineraryItem(sequence=0, title="برنامه سفر", description=body)], []
    for i, m in enumerate(matches):
        description = body[m.end():matches[i + 1].start() if i + 1 < len(matches) else len(body)].strip()
        number = ORDINALS.index(m[1]) + 1 if m[1] in ORDINALS else int(m[1])
        names = [s.strip() for s in m[2].split("/") if s.strip()] if m[2] else []
        if not names:
            overnight = re.search(r"اقامت در\s*([^،.\n]+)", description)
            marker = re.search(r"=\s*([^\n]+)", description)
            if overnight:
                names = [overnight[1].strip()]
            elif marker:
                names = [re.sub(r"^هتل\s+", "", marker[1]).strip()]
        # The source uses both "اقامت در هتل تهران" and "= اقامت لیما".
        names = [re.sub(r"^(?:(?:هتل|اقامت)\s+)+", "", name).strip() for name in names]
        names = [name for name in names if name and text_key(name) not in ("فرودگاهی", "هتل", "محل اقامت", "اقامت")]
        for name in names:
            if not stops or stops[-1].name != name:
                stops.append(Location(name=name))
        entry_date = None
        if re.search(r"1[34]\d{2}/\d{1,2}/\d{1,2}", description.translate(DIGITS)):
            entry_date = date_value(description.splitlines()[0])[1][0]
        entries.append(ItineraryItem(sequence=i, day_number=number,
                                    title=m[0].strip(), description=description,
                                    location=Location(name=names[-1]) if len(names) == 1 else None, date=entry_date))
    return entries, stops


def price_components(text, offer_id, source_id, basis):
    # Source uses $ for dollars (explicit dollar settlement notes); never add it to IRR.
    components = []
    normalized = text.translate(DIGITS)
    for index, part in enumerate(normalized.split("+")):
        part = part.strip()
        match = re.fullmatch(r"(?:(\$|USD|EUR|€)\s*)?([\d,٬]+(?:\.\d+)?)\s*(ریال|تومان|دلار|یورو|USD|EUR|\$|€)?", part)
        if not match:
            continue
        unit = match[1] or match[3]
        if not unit:
            continue
        canonical = {"$": "USD", "€": "EUR"}.get(unit, unit)
        c = money_component(stable_id(SLUG, "money", offer_id, index),
                            {"unit": canonical, "amount_text": match[2]}, source_ids=[source_id], charge_basis=basis)
        c.original_unit, c.original_amount_text = unit, part
        components.append(c)
    return components


def normalize(observation, archive_path):
    payload, sid = observation.payload, observation.reference.source_key
    detail, memberships = payload["detail"], [dict(m) for m in payload["memberships"]]
    facts = detail["facts"]
    product_id = stable_id(SLUG, "tour", sid)
    sources, evidence = [], []

    def source(capture):
        id_ = stable_id(SLUG, "source", sid, capture["id"])
        if not any(s.id == id_ for s in sources):
            raw = {"html": capture["html"], "facts": capture["facts"], "response_sha256": capture["response_hash"],
                   "public_html_sha256": capture["html_hash"]}
            sources.append(SourceObservation(id=id_, agency_id=SLUG, source_url=capture["url"],
                          observed_at=capture["observed_at"], source_type=capture["kind"],
                          snapshot_id=capture["id"], content_hash=content_hash(raw),
                          archive_path=f"{archive_path}#snapshot={capture['id']}", raw_payload=raw))
        return id_

    detail_source = source(detail)
    for m in memberships:
        m["source_id"] = source(m["source"])

    def ev(entity, field, raw, source_id=detail_source, selector="#serviceContent", status="observed"):
        capture = next(s for s in sources if s.id == source_id)
        evidence.append(Evidence(id=stable_id(SLUG, "evidence", entity.id, field, source_id, len(evidence)),
                        entity_id=entity.id, field_path=field, source_id=source_id, selector=selector,
                        raw_value=raw, extraction_method="hipersia_public_html_v1", value_status=status,
                        observed_at=capture.observed_at))

    def entity(kind, *parts):
        return dict(id=stable_id(SLUG, kind, sid, *parts), agency_id=SLUG,
                    source_ids=[detail_source], observed_at=detail["observed_at"], extraction_version=VERSION)

    visible = [m for m in memberships if m["visible"]]
    card_members = sorted(memberships, key=lambda m: m["source"]["observed_at"], reverse=True)
    card = card_members[0]["card"] if card_members else {}
    text = "\n".join(facts["sections"])
    duration_raw = labeled(text, ["مدت", "مدت سفر"]) or facts.get("duration") or card.get("duration", "")
    itinerary, stops = program(text)
    choice_text = next((line for line in text.splitlines() if "روز" in line and "انتخاب" in line), None)
    if choice_text:
        # Candidate excursions are preserved; the chosen route is unknown.
        stops = []
    product = TourProduct(id=product_id, agency_id=SLUG, source_tour_id=sid,
            source_ids=[s.id for s in sources], canonical_url=observation.reference.source_url,
            source_urls=[s.source_url for s in sources], title=facts["title"], language="fa",
            summary=card.get("subtitle") or None, description=facts["text"], duration=parse_duration(duration_raw),
            itinerary=itinerary, destination_stops=stops, route_order_known=True if stops else None,
            publication_status="listed" if visible else "archived", listing_visibility="visible" if visible else "unlisted",
            currently_offered=None, listing_checked_at=max((m["source"]["observed_at"] for m in memberships), default=None),
            current_listing_urls=[m["seed"] for m in visible], observed_at=detail["observed_at"],
            extraction_version=VERSION, categories=list(dict.fromkeys(m["source"]["facts"]["title"] for m in memberships)),
            quality_flags=["inventory_not_verified"] + (["last_detail_refresh_failed"] if payload["detail_status"] != "complete" else []),
            extra_attributes={"public_sections": facts["sections"], "card_occurrences": [m["card"] for m in memberships]})
    if choice_text:
        product.extra_attributes["itinerary_selection_text"] = choice_text
        product.quality_flags.append("itinerary_day_choices")
        product.duration.flexible = True
        ev(product, "extra_attributes.itinerary_selection_text", choice_text)
    day_labels = [entry.day_number for entry in itinerary if entry.day_number]
    if any(right <= left for left, right in zip(day_labels, day_labels[1:])):
        product.quality_flags.append("non_monotonic_source_day_labels")
    for field, raw in [("title", facts["title"]), ("description", facts["text"]), ("duration", duration_raw),
                       ("itinerary", text), ("destination_stops", text)]:
        if raw:
            ev(product, field, raw)
    for m in memberships:
        ev(product, "listing_visibility", {"visible": m["visible"], "card": m["card"]}, m["source_id"], "article.col-12.h-100")
    origin = labeled(text, ["محل حرکت", "مبدا", "مبدأ"])
    if origin:
        product.origin_options = [Location(name=origin)]
        ev(product, "origin_options", origin)
    difficulty = labeled(text, ["میزان فعالیت", "درجه سختی"])
    if difficulty:
        product.physical_difficulty = difficulty
        ev(product, "physical_difficulty", difficulty)

    departures = []
    departure_raw = labeled(text, ["زمان حرکت", "تاریخ حرکت", "تاریخ سفر"])
    if departure_raw:
        if any(s in text_key(departure_raw) for s in ("با شما", "همه روز", "هر روز", "انتخاب")):
            schedule, values = "on_request", [DateSpec(original_text=departure_raw)]
        else:
            schedule, values = date_value(departure_raw)
        for i, value in enumerate(values):
            expired = bool(value.iso_date and value.iso_date < detail["observed_at"][:10])
            dep = DepartureOption(**entity("departure", i), tour_id=product_id, schedule_type=schedule,
                      start=value, duration=product.duration, date_selection_required=schedule == "on_request",
                      availability_status="expired" if expired else "on_request" if schedule == "on_request" else "unknown")
            if schedule == "window":
                dep.start_window = values
            departures.append(dep)
            ev(dep, "start", departure_raw, status=value.value_status)

    hotels, stays = [], []
    pattern = re.compile(r"^(\d+)\s*شب اقامت در\s*(.+?)\s*هتل\s*([1-5])\s*ستاره\s+(.+)$")
    for line in text.splitlines():
        m = pattern.match(line.translate(DIGITS))
        if not m:
            continue
        name = re.sub(r"\s*\(OR SAME\)\s*", "", m[4], flags=re.I).strip()
        hotel = Hotel(**entity("hotel", len(hotels)), name=name, location=Location(name=m[2].strip()),
                      star_rating=int(m[3]), star_rating_source="published hotel-night clause")
        hotels.append(hotel)
        stays.append(StayItem(hotel_id=hotel.id, nights=int(m[1])))
        ev(hotel, "name", line)
        ev(hotel, "location", line)
        ev(hotel, "star_rating", line)
    accommodations = []
    if stays:
        option = AccommodationOption(**entity("accommodation", 0), tour_id=product_id, stay_items=stays,
                                     selection_mode="fixed", substitution_policy="\n".join(line for line in text.splitlines() if "هتل" in line and ("SAME" in line or "تغییر" in line)))
        accommodations.append(option)
        ev(option, "stay_items", text)

    services_raw = subsection(text, "سایر خدمات|خدمات تور", "نکات|توجه داشته باشید")
    if not services_raw and "برنامه سفر" in text and "شب اقامت" in text.split("برنامه سفر", 1)[0]:
        services_raw = text.split("برنامه سفر", 1)[0].strip()
    for line in services_raw.splitlines():
        if not line.strip():
            continue
        excluded = "عهده" in line or "اختیاری" in line
        product.services.append(Service(description=line, inclusion_status="excluded" if excluded else "included"))
    if product.services:
        ev(product, "services", services_raw)
    policies_raw = subsection(text, "نکات|توجه داشته باشید", "نسخه انگلیسی")
    policies = Policies(original_text=policies_raw or None,
                        cancellation_rules=[{"original_text": line} for line in policies_raw.splitlines() if "کنسلی" in line or "لغو" in line])
    transports = []
    for label in ("وسیله نقلیه اصلی", "وسیله نقلیه محلی"):
        raw = labeled(text, [label])
        if raw:
            mode = "flight" if "هواپیما" in raw else "unknown"
            t = TransportOption(**entity("transport", len(transports)), tour_id=product_id, name=label,
                    segments=[TransportSegment(id=stable_id(SLUG, "segment", sid, label), sequence=0, mode=mode, original_text=raw)])
            transports.append(t)
            ev(t, "segments", raw)

    offers = []
    def offer(raw_price, label, basis, source_id, key, kind):
        o = Offer(**{**entity("offer", key), "source_ids": [source_id]}, tour_id=product_id,
                  price_kind=kind, advertised_price_text=raw_price or None, price_completeness="unknown",
                  booking_url=product.canonical_url, booking_method="agency_confirmation", requires_confirmation=True,
                  availability_status="expired" if departures and all(d.availability_status == "expired" for d in departures) else "unknown",
                  price_observed_at=next(s.observed_at for s in sources if s.id == source_id), policies=policies)
        components = price_components(raw_price, o.id, source_id, basis)
        if components:
            o.price_lines = [PriceLine(id=stable_id(SLUG, "price_line", o.id), offer_id=o.id, components=components,
                                     original_label=label or None, charge_basis=basis, source_ids=[source_id])]
            if len(components) != len(raw_price.split("+")):
                o.quality_flags.append("unparsed_price_component")
        else:
            o.price_kind = "unknown"
        if policies_raw:
            if detail_source not in o.source_ids:
                o.source_ids.append(detail_source)
            ev(o, "policies", policies_raw)
        ev(o, "price_lines", raw_price, source_id, "tr.servicePriceRow" if source_id == detail_source else "article.col-12.h-100")
        for c in components:
            ev(c, "amount_decimal", c.original_amount_text, source_id)
        offers.append(o)
    for i, row in enumerate(facts["prices"]):
        offer(row["price"], row["label"], row["basis"], detail_source, f"row-{i}", "indicative")
    for i, m in enumerate(memberships):
        if m["card"].get("price"):
            offer(m["card"]["price"], "native list advertisement", "unknown", m["source_id"], f"card-{i}", "from")
    if not offers:
        offer("", "", "unknown", detail_source, "unknown", "unknown")
    return NormalizedTourBundle(agency=IDENTITY, product=product, departures=departures, hotels=hotels,
            accommodation_options=accommodations, transport_options=transports, offers=offers, sources=sources, evidence=evidence)

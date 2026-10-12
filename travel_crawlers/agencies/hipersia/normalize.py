"""Conservative source-to-domain mapping, with explicit unknowns and evidence."""

import re

import jdatetime

from travel_crawlers.catalog import content_hash
from travel_crawlers.domain import (
    AccommodationOption, DateSpec, DepartureOption, Evidence, Hotel, ItineraryItem,
    Location, NormalizedTourBundle, Offer, Policies, PriceLine, Service,
    SourceObservation, StayItem, TourProduct, TourVariant, TransportOption, TransportSegment,
)
from travel_crawlers.normalization import DIGITS, money_component, parse_dates, parse_duration, stable_id, text_key

from .config import IDENTITY, SLUG

VERSION = "hipersia-public-v4"
ORDINALS = ["اول", "دوم", "سوم", "چهارم", "پنجم", "ششم", "هفتم", "هشتم", "نهم", "دهم",
            "یازدهم", "دوازدهم", "سیزدهم", "چهاردهم", "پانزدهم", "شانزدهم", "هفدهم", "هجدهم", "نوزدهم", "بیستم"]
DAY = re.compile(r"(?m)^روز\s+(" + "|".join(ORDINALS) + r"|\d+)(?:\s*\(([^)]+)\))?\s*[:：]\s*")


def meal_code(raw):
    """Only explicit member labels supply a filter code; keep raw text separately."""
    codes = {text_key(code): code for code in ("BB", "HB", "FB", "AI", "UAI", "UI", "RO")}
    codes.update({"صبحانه": "BB", "فقط صبحانه": "BB", "صبحانه و یک وعده": "HB",
                  "صبحانه و شام": "HB", "صبحانه و ناهار": "HB", "سه وعده": "FB",
                  "صبحانه و ناهار و شام": "FB", "بدون وعده غذایی": "RO"})
    return codes.get(text_key(raw))


def transport_mode(raw):
    # Exact vehicle labels or an explicit leading mode; never classify generic
    # "tourist vehicle" as bus, or extract a mode from a connecting-flight aside.
    key = text_key(raw)
    if re.search(r"(?:\s(?:یا|و|به همراه)\s|/)(?:هواپیما|پرواز|قطار|اتوبوس|خودرو|سواری|ماشین|ون|فری|کروز|پیاده)(?:\s|$)", key):
        return "unknown"
    for mode, labels in {"flight": ("هواپیما", "پرواز"), "train": ("قطار",),
                         "bus": ("اتوبوس",), "car": ("خودرو", "سواری", "ماشین", "ون", "مینی بوس"),
                         "ferry": ("فری",), "cruise": ("کروز",), "walking": ("پیاده",)}.items():
        if any(key == label or key.startswith(label + " ") for label in labels):
            return mode
    return "unknown"


def date_value(text):
    normalized = text.translate(DIGITS)
    matches = list(re.finditer(r"(?<!\d)(1[34]\d{2})[/.-](\d{1,2})[/.-](\d{1,2})(?!\d)", normalized))
    if len(matches) > 1:
        if len(matches) == 2 and "تا" in normalized[matches[0].end():matches[1].start()]:
            endpoints = [date_value(m[0])[1][0] for m in matches]
            if all(value.iso_date for value in endpoints) and endpoints[0].iso_date <= endpoints[1].iso_date:
                for value in endpoints:
                    value.original_text = text
                return "window", endpoints
        return "unknown", [DateSpec(original_text=text, original_calendar="jalali", value_status="ambiguous")]
    m = matches[0] if matches else None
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
        match = re.fullmatch(r"(?:(\$|USD|EUR|€)\s*)?((?:\d{1,3}(?:[,٬]\d{3})+|\d+)(?:\.\d+)?)\s*(ریال|تومان|دلار|یورو|USD|EUR|\$|€)?", part)
        if not match:
            continue
        unit = match[1] or match[3]
        if not unit:
            continue
        canonical = {"$": "USD", "€": "EUR"}.get(unit, unit)
        c = money_component(stable_id(SLUG, "money", offer_id, index),
                            {"unit": canonical, "amount_text": match[2].replace(",", "").replace("٬", "")},
                            source_ids=[source_id], charge_basis=basis)
        c.original_unit, c.original_amount_text = unit, part
        components.append(c)
    return components


def normalize(observation, archive_path):
    payload, sid = observation.payload, observation.reference.source_key
    detail, memberships = payload["detail"], [dict(m) for m in payload["memberships"]]
    facts = detail["facts"]
    relationships = facts.get("relationships")
    if relationships is None:
        from .extract import parse_detail
        facts = parse_detail(detail["html"], sid, sanitized=True)[0]
        detail = {**detail, "facts": facts, "parser_version": facts["relationships"]["scope"]["parser_version"]}
        relationships = facts["relationships"]
    groups = relationships["authored_groups"]
    group_registry = {g["key"]: g for category in ("authored_groups", "accommodation_groups", "price_tables")
                      for g in relationships[category]}
    cell_selectors = {c["key"]: c["selector"] for row in facts["prices"] for c in row.get("cells", [])}
    scoped_conditions, conflicts = {}, {}

    def field_values(group, labels):
        return list(dict.fromkeys(value for line in group["condition_text"].splitlines()
                                  if (value := labeled(line, labels))))

    def condition(field, labels):
        records = [{"group_key": g["key"], "values": field_values(g, labels), "selector": g["selector"]} for g in groups]
        records = [r for r in records if r["values"]]
        scoped_conditions[field] = records
        unique = list(dict.fromkeys(v for r in records for v in r["values"]))
        if len(unique) > 1:
            conflicts[field] = records
            return None
        return unique[0] if unique else None

    def group_ref(key):
        record = group_registry.get(key, {})
        return {"capture_id": detail["id"], "source_url": detail["url"],
                "parser_version": relationships["scope"]["parser_version"], "group_key": key,
                "published_id": record.get("published_id")}
    product_id = stable_id(SLUG, "tour", sid)
    sources, evidence = [], []

    def source(capture):
        id_ = stable_id(SLUG, "source", sid, capture["id"], capture.get("parser_version", "legacy"))
        if not any(s.id == id_ for s in sources):
            raw = {"html": capture["html"], "facts": capture["facts"], "response_sha256": capture["response_hash"],
                   "public_html_sha256": capture["html_hash"], "parser_version": capture.get("parser_version")}
            sources.append(SourceObservation(id=id_, agency_id=SLUG, source_url=capture["url"],
                          observed_at=capture["observed_at"], source_type=capture["kind"],
                          snapshot_id=capture["id"], content_hash=content_hash(raw),
                          archive_path=f"{archive_path}#snapshot={capture['id']}", raw_payload=raw))
        return id_

    detail_source = source(detail)
    for m in memberships:
        m["source_id"] = source(m["source"])

    def ev(entity, field, raw, source_id=detail_source, selector="#serviceContent", status="observed", json_path=None):
        capture = next(s for s in sources if s.id == source_id)
        evidence.append(Evidence(id=stable_id(SLUG, "evidence", entity.id, field, source_id, len(evidence)),
                        entity_id=entity.id, field_path=field, source_id=source_id, selector=selector, json_path=json_path,
                        raw_value=raw, extraction_method="hipersia_public_html_v3", value_status=status,
                        observed_at=capture.observed_at))

    def entity(kind, *parts):
        return dict(id=stable_id(SLUG, kind, sid, *parts), agency_id=SLUG,
                    source_ids=[detail_source], observed_at=detail["observed_at"], extraction_version=VERSION)

    visible = [m for m in memberships if m["visible"]]
    card_members = sorted(memberships, key=lambda m: m["source"]["observed_at"], reverse=True)
    card = card_members[0]["card"] if card_members else {}
    text = "\n".join(facts["sections"])
    duration_raw = condition("duration", ["مدت", "مدت سفر"])
    partial_duration = len(groups) > 1 and len(scoped_conditions["duration"]) != len(groups)
    if partial_duration:
        duration_raw = None
    elif "duration" not in conflicts:
        duration_raw = duration_raw or facts.get("duration") or card.get("duration", "")
    programs = [(g, *program(g["field_text"])) for g in groups]
    programs = [(g, entries, stops) for g, entries, stops in programs if entries]
    itinerary, stops = (programs[0][1], programs[0][2]) if len(programs) == 1 else ([], [])
    choice_text = next((line for g in groups for line in g["text"].splitlines() if "روز" in line and "انتخاب" in line), None)
    if choice_text:
        # Candidate excursions are preserved; the chosen route is unknown.
        stops = []
    product = TourProduct(id=product_id, agency_id=SLUG, source_tour_id=sid,
            source_ids=[s.id for s in sources], canonical_url=observation.reference.source_url,
            source_urls=[s.source_url for s in sources], title=facts["title"], language="fa",
            summary=card.get("subtitle") or None, description=facts["text"], duration=parse_duration(duration_raw or ""),
            itinerary=itinerary, destination_stops=stops, route_order_known=True if stops else None,
            publication_status="listed" if visible else "archived", listing_visibility="visible" if visible else "unlisted",
            currently_offered=None, listing_checked_at=None, current_listing_urls=[], observed_at=detail["observed_at"],
            extraction_version=VERSION, categories=list(dict.fromkeys(m["source"]["facts"]["title"] for m in memberships)),
            quality_flags=["inventory_not_verified"] + (["last_detail_refresh_failed"] if payload["detail_status"] != "complete" else []),
            extra_attributes={"public_sections": facts["sections"], "card_occurrences": [m["card"] for m in memberships],
                "publication_listing": {"checked_at": max((m["source"]["observed_at"] for m in memberships), default=None),
                                        "urls": list(dict.fromkeys(m["seed"] for m in visible))},
                "relationship_scope": {**relationships["scope"], "capture_id": detail["id"]},
                "source_accommodation_groups": relationships["accommodation_groups"],
                "source_conditions": scoped_conditions})
    if partial_duration:
        product.quality_flags.append("partially_scoped_source_duration")
    if len(programs) > 1:
        product.quality_flags.append("multiple_source_programs_unknown_sequence")
        product.extra_attributes["program_groups"] = [{"source_group_ref": group_ref(g["key"]),
            "itinerary": [e.model_dump(mode="json") for e in entries]} for g, entries, _ in programs]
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
            if field in ("itinerary", "destination_stops"):
                for g, entries, source_stops in programs:
                    ev(product, field, g["field_text"], selector=g["selector"],
                       status="ambiguous" if len(programs) > 1 or (field == "destination_stops" and not stops) else "observed")
            else:
                ev(product, field, raw)
    for m in memberships:
        ev(product, "listing_visibility", {"visible": m["visible"], "card": m["card"]}, m["source_id"],
           m["card"].get("source_group", {}).get("selector", "article.col-12.h-100"))
        ev(product, "extra_attributes.publication_listing", {"url": m["seed"], "visible": m["visible"],
            "checked_at": m["source"]["observed_at"]}, m["source_id"],
            m["card"].get("source_group", {}).get("selector", "article.col-12.h-100"))
    condition("origins", ["محل حرکت", "مبدا", "مبدأ"])
    origins = list(dict.fromkeys(v for r in scoped_conditions["origins"] for v in r["values"]))
    if origins:
        product.origin_options = [Location(name=origin) for origin in origins]
        ev(product, "origin_options", scoped_conditions["origins"])
    difficulty = condition("physical_difficulty", ["میزان فعالیت", "درجه سختی"])
    if difficulty:
        product.physical_difficulty = difficulty
        ev(product, "physical_difficulty", difficulty)

    variants, variant_groups, origin_groups = [], {}, {}
    for group in groups:
        owned_origins = field_values(group, ["محل حرکت", "مبدا", "مبدأ"])
        if len(owned_origins) == 1:
            origin_groups[group["key"]] = Location(name=owned_origins[0])
        owned_durations = field_values(group, ["مدت", "مدت سفر"])
        if len(owned_durations) == 1:
            variant = TourVariant(**entity("variant", detail["id"], group["key"]), tour_id=product_id,
                                  duration=parse_duration(owned_durations[0]),
                                  origin_options=[origin_groups[group["key"]]] if group["key"] in origin_groups else [])
            variant.extra_attributes["source_group_ref"] = group_ref(group["key"])
            variants.append(variant)
            variant_groups[group["key"]] = variant
            ev(variant, "duration", owned_durations[0], selector=group["selector"])

    departures, departure_groups = [], {}
    for group in groups:
        departure_values = field_values(group, ["زمان حرکت", "تاریخ حرکت", "تاریخ سفر"])
        if len(departure_values) != 1:
            if departure_values:
                conflicts["departures:" + group["key"]] = departure_values
            continue
        departure_raw = departure_values[0]
        if any(s in text_key(departure_raw) for s in ("با شما", "همه روز", "هر روز", "انتخاب")):
            schedule, values = "on_request", [DateSpec(original_text=departure_raw)]
        else:
            schedule, values = date_value(departure_raw)
        for i, value in enumerate(values):
            expired = bool(value.iso_date and value.iso_date < detail["observed_at"][:10])
            dep = DepartureOption(**entity("departure", detail["id"], group["key"], i), tour_id=product_id, schedule_type=schedule,
                      start=value, duration=variant_groups[group["key"]].duration if group["key"] in variant_groups else product.duration,
                      date_selection_required=schedule == "on_request",
                      availability_status="expired" if expired else "on_request" if schedule == "on_request" else "unknown")
            if schedule == "window":
                dep.start_window = values
            departures.append(dep)
            dep.extra_attributes["source_group_ref"] = group_ref(group["key"])
            if group["key"] in variant_groups:
                dep.variant_id = variant_groups[group["key"]].id
                variant_groups[group["key"]].departure_ids.append(dep.id)
            departure_groups.setdefault(group["key"], []).append(dep.id)
            ev(dep, "start", departure_raw, selector=group["selector"], status=value.value_status)

    hotels, accommodations, accommodation_by_group = [], [], {}
    for group in relationships["accommodation_groups"]:
        stays = []
        for member in group["members"]:
            if member["status"] != "complete":
                continue
            hotel = Hotel(**entity("hotel", detail["id"], group["key"], member["key"]), name=member["name"],
                          location=Location(name=member["city"]), star_rating=member["stars"],
                          star_rating_source="published hotel-night clause")
            hotel.extra_attributes.update(source_group_ref=group_ref(group["key"]),
                source_member_key=member["key"], member_ordinal=member["ordinal"])
            hotels.append(hotel)
            stays.append(StayItem(hotel_id=hotel.id, nights=member["nights"], meal_plan=meal_code(member["meal_plan"]),
                                  meal_plan_description=member["meal_plan"]))
            for field in ("name", "location", "star_rating"):
                ev(hotel, field, member["text"], selector=member["selector"])
        if group["status"] != "complete":
            product.quality_flags.append("incomplete_accommodation_group")
        if not stays:
            continue
        option = AccommodationOption(**entity("accommodation", detail["id"], group["key"]), tour_id=product_id,
            stay_items=stays, selection_mode=group["selection_mode"] if group["status"] == "complete" else "unknown",
            substitution_policy="\n".join(line for line in group["text"].splitlines() if "SAME" in line or "تغییر" in line) or None,
            extra_attributes={"source_group_ref": group_ref(group["key"]), "association_status": group["status"],
                              "expected_members": group["member_count"], "recognized_members": group["recognized_members"]})
        accommodations.append(option)
        if group["status"] == "complete":
            accommodation_by_group[group["key"]] = option.id
        ev(option, "stay_items", group["members"], selector=group["selector"])
        for i, member in enumerate(m for m in group["members"] if m["status"] == "complete"):
            ev(option, f"stay_items[{i}].nights", member["nights"], selector=member["selector"])
            if member["meal_plan"] is not None:
                ev(option, f"stay_items[{i}].meal_plan", member["meal_plan"], selector=member["selector"])

    service_sections = []
    for group in groups:
        body = group["field_text"]
        service_text = subsection(body, "سایر خدمات|خدمات تور", "نکات|توجه داشته باشید")
        if not service_text and "برنامه سفر" in body and "شب اقامت" in body.split("برنامه سفر", 1)[0]:
            service_text = body.split("برنامه سفر", 1)[0].strip()
        service_sections.append(service_text)
    services_raw = "\n".join(s for s in service_sections if s)
    for line in services_raw.splitlines():
        if not line.strip():
            continue
        excluded = "عهده" in line or "اختیاری" in line
        product.services.append(Service(description=line, inclusion_status="excluded" if excluded else "included"))
    if product.services:
        ev(product, "services", services_raw)
    policy_groups = {g["key"]: subsection(g["field_text"], "نکات|توجه داشته باشید", "نسخه انگلیسی") for g in groups}
    policy_values = list(dict.fromkeys(s for s in policy_groups.values() if s))
    policies_raw = policy_values[0] if len(policy_values) == 1 else ""
    transports, transport_groups = [], {}
    for group in groups:
        segments, raw_labels = [], []
        for label in ("وسیله نقلیه اصلی", "وسیله نقلیه محلی"):
            values = field_values(group, [label])
            if len(values) != 1:
                if values:
                    conflicts[label + ":" + group["key"]] = values
                continue
            raw = values[0]
            segments.append(TransportSegment(id=stable_id(SLUG, "segment", sid, detail["id"], group["key"], label),
                            sequence=len(segments), mode=transport_mode(raw), original_text=raw))
            raw_labels.append({"label": label, "value": raw})
        if segments:
            t = TransportOption(**entity("transport", detail["id"], group["key"]), tour_id=product_id,
                                segments=segments, extra_attributes={"source_group_ref": group_ref(group["key"])})
            transports.append(t)
            transport_groups[group["key"]] = t.id
            if group["key"] in variant_groups:
                variant_groups[group["key"]].transport_option_ids.append(t.id)
            ev(t, "segments", raw_labels, selector=group["selector"])

    offers = []
    def offer(raw_price, label, basis, source_id, key, kind, row=None):
        row = row or {}
        owned_departures = departure_groups.get(row.get("authored_group_key"), [])
        related_departures = [d for d in departures if d.id in owned_departures]
        if not related_departures and len(departure_groups) == 1 and len(groups) == 1:
            related_departures = departures
        owned_policy = policy_groups.get(row.get("authored_group_key"), policies_raw)
        policies = Policies(original_text=owned_policy or None,
            cancellation_rules=[{"original_text": line} for line in owned_policy.splitlines() if "کنسلی" in line or "لغو" in line])
        o = Offer(**{**entity("offer", key), "source_ids": [source_id]}, tour_id=product_id,
                  price_kind=kind, advertised_price_text=raw_price or None, price_completeness="unknown",
                  booking_url=product.canonical_url, booking_method="agency_confirmation", requires_confirmation=True,
                  availability_status="expired" if related_departures and all(d.availability_status == "expired" for d in related_departures) else "unknown",
                  price_observed_at=next(s.observed_at for s in sources if s.id == source_id), policies=policies)
        if row:
            o.extra_attributes.update(source_group_ref=group_ref(row["parent_key"]), source_member_key=row["key"],
                member_ordinal=row["ordinal"], association_status=row["association_status"],
                price_extraction_status=row["status"], header_keys=row["header_keys"])
            o.accommodation_option_id = accommodation_by_group.get(row.get("accommodation_group_key"))
            o.departure_ids = owned_departures
            if owned_departures and all(d.schedule_type == "fixed" and d.start and d.start.iso_date
                                        and d.start.precision == "day" for d in related_departures):
                o.departure_scope = "specified"
            owner = row.get("authored_group_key")
            o.origin = origin_groups.get(owner)
            o.variant_id = variant_groups[owner].id if owner in variant_groups else None
            o.transport_option_id = transport_groups.get(owner)
            for field in ("departure_scope", "departure_ids", "origin", "variant_id", "transport_option_id"):
                value = getattr(o, field)
                if value and value != "unknown":
                    ev(o, field, {"source_group_ref": group_ref(owner), "value": value.model_dump(mode="json")
                                  if hasattr(value, "model_dump") else value}, selector=row["selector"])
            if o.accommodation_option_id is None:
                o.quality_flags.append("accommodation_association_unknown")
            if row["status"] != "complete":
                o.quality_flags.append("partial_source_price_row")
        components = price_components(raw_price, o.id, source_id, basis)
        if components:
            o.price_lines = [PriceLine(id=stable_id(SLUG, "price_line", o.id), offer_id=o.id, components=components,
                                     original_label=label or None, charge_basis=basis, source_ids=[source_id])]
            if len(components) != len(raw_price.split("+")):
                o.quality_flags.append("unparsed_price_component")
        else:
            o.price_kind = "unknown"
        if owned_policy:
            if detail_source not in o.source_ids:
                o.source_ids.append(detail_source)
            ev(o, "policies", owned_policy)
        price_selector = cell_selectors.get(row.get("price_cell_key"), row.get("selector", "article.col-12.h-100"))
        ev(o, "price_lines", raw_price, source_id, price_selector)
        if row and o.price_lines:
            ev(o.price_lines[0], "charge_basis", {"basis": basis, "header_keys": row["header_keys"]},
               selector=row["selector"], status="observed" if basis != "unknown" else "ambiguous")
        if row:
            ev(o, "accommodation_option_id", {"target_group": row.get("accommodation_group_key"),
                "association_status": row["association_status"]}, selector=row["selector"],
                status="observed" if o.accommodation_option_id else "ambiguous")
        for c in components:
            ev(c, "amount_decimal", c.original_amount_text, source_id, price_selector)
        offers.append(o)
    for i, row in enumerate(facts["prices"]):
        offer(row["price"], row["label"], row["basis"], detail_source, f"{detail['id']}:{row['key']}", "indicative", row)
    for i, m in enumerate(memberships):
        if m["card"].get("price"):
            offer(m["card"]["price"], "native list advertisement", "unknown", m["source_id"], f"card-{i}", "from")
    if not offers:
        offer("", "", "unknown", detail_source, "unknown", "unknown")
    if conflicts:
        product.extra_attributes["unresolved_conditions"] = conflicts
        product.quality_flags.append("conflicting_source_conditions")
    if any(g["status"] != "complete" for g in relationships["accommodation_groups"]) or any(
            p["status"] != "complete" or p["association_status"] == "partial" for p in facts["prices"]) or any(
            t["extraction_status"] != "complete" for t in relationships["price_tables"]):
        product.quality_flags.append("source_relationships_partial")
    return NormalizedTourBundle(agency=IDENTITY, product=product, variants=variants, departures=departures, hotels=hotels,
            accommodation_options=accommodations, transport_options=transports, offers=offers, sources=sources, evidence=evidence)

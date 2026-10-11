"""Evidence-backed mapping of Tahagasht archive records to the shared tour model."""

import json
import re
from collections import defaultdict
from datetime import date, timedelta

from travel_crawlers.catalog import content_hash
from travel_crawlers.domain import (
    AccommodationOption,
    DateSpec,
    DepartureOption,
    Evidence,
    Hotel,
    ItineraryItem,
    Location,
    NormalizedTourBundle,
    Offer,
    PaymentPolicy,
    Policies,
    PriceLine,
    Service,
    SourceObservation,
    StayItem,
    TourProduct,
    TourVariant,
    TransportOption,
    TransportSegment,
)
from travel_crawlers.normalization import (
    DIGITS,
    money_component,
    parse_dates,
    parse_duration,
    stable_id,
    text_key,
)

from .availability import AVAILABILITY_MODE, availability_basis, published_schedule


def loaded(value, fallback=None):
    return json.loads(value) if isinstance(value, str) and value else fallback


class Mapper:
    def __init__(self, raw, agency, version):
        self.raw, self.agency, self.version = raw, agency, version
        self.tour_id = raw.reference.id
        self.sources, self.evidence = [], []

    def id(self, kind, *parts):
        return stable_id(self.agency.id, kind, self.tour_id, *parts)

    def source(self, url, kind, payload, at=None, snapshot=None):
        sha = content_hash(payload)
        source = SourceObservation(id=self.id("source", url, kind, sha), agency_id=self.agency.id,
                                   source_url=url, observed_at=at or self.raw.observed_at, source_type=kind,
                                   snapshot_id=str(snapshot) if snapshot is not None else None, content_hash=sha,
                                   archive_path=self.raw.payload.get("archive_path"), raw_payload=payload)
        if not any(s.id == source.id for s in self.sources):
            self.sources.append(source)
        return source

    def meta(self, id_, source):
        return {"id": id_, "agency_id": self.agency.id, "source_ids": [source.id],
                "observed_at": source.observed_at, "first_seen_at": source.observed_at,
                "last_seen_at": source.observed_at, "extraction_version": self.version}

    def proof(self, entity, field, value, source, path, status="observed", derivation=None):
        proof = Evidence(id=self.id("evidence", entity, field, source.id, path), entity_id=entity,
                         field_path=field, source_id=source.id, raw_value=value,
                         raw_text=value if isinstance(value, str) else None, json_path=path,
                         extraction_method="tahagasht_archive_mapping", value_status=status,
                         derivation=derivation, observed_at=source.observed_at)
        # Multiple associations can support the same derived field without duplicates.
        if not any(e.id == proof.id for e in self.evidence):
            self.evidence.append(proof)


def config_location(config, prefix):
    name = config.get(prefix + "-city-fa") or config.get(prefix + "-city-en")
    if not name and not config.get(prefix + "-code"):
        return None
    return Location(name=name or config.get(prefix + "-title"), city=name,
                    names_by_language={language: config[prefix + "-city-" + language]
                                       for language in ("fa", "en") if config.get(prefix + "-city-" + language)},
                    country_code=config.get(prefix + "-country-code"),
                    country_name=config.get(prefix + "-country-fa") or config.get(prefix + "-country-en"),
                    code=config.get(prefix + "-code"), code_system="IATA",
                    terminal_name=config.get(prefix + "-title"),
                    terminal_type="all_airports" if "|is_all" in config.get(prefix + "-text", "") else "airport",
                    location_type="city")



def itinerary_locations(text):
    """Accept only complete, explicit nights/city clauses in their source order."""
    if not text:
        return []
    clauses = re.split(r"\s*(?:[،,;+]|\s+-\s+|\s+و\s+|\s+)\s*(?=(?:\d+|ا)\s*شب)", text.translate(DIGITS))
    parsed = [re.fullmatch(r"\s*(\d+|ا)\s*شب\s+(?:در\s+)?([^\d\n]+?)\s*", clause) for clause in clauses]
    if not parsed or not all(parsed):
        return []
    return [Location(name=match[2].strip(), city=match[2].strip(), location_type="destination") for match in parsed]


def traveler_line(mapper, offer_id, ordinal, row, source):
    label = row.get("traveler_room_label") or row.get("label") or ""
    key = text_key(label)
    category = "child" if "کودک" in key else "infant" if "نوزاد" in key else "adult" if any(x in key for x in ("نفر", "تخته", "تخت اضافه")) else "unspecified"
    occupancy = 2 if re.search(r"(?:2|دو)\s*تخته", key) else 1 if re.search(r"(?:1|یک)\s*تخته", key) else None
    bed = "without_bed" if "بدون تخت" in key else "with_bed" if "با تخت" in key else "extra_bed" if "تخت اضافه" in key else "unknown"
    age_match = re.search(r"(\d+)\s*(?:تا|-)\s*(\d+)\s*سال", key)
    basis = "per_person" if any(x in key for x in ("نفر", "کودک", "نوزاد")) else "unknown"
    id_ = mapper.id("price_line", offer_id, ordinal)
    raw_components = loaded(row.get("components_json"), []) if "components_json" in row else row.get("components", [])
    components = [money_component(mapper.id("component", id_, i), c, source_ids=[source.id], charge_basis=basis)
                  for i, c in enumerate(raw_components)]
    flags = []
    if category in ("child", "infant") and not age_match:
        flags.append("age_rule_not_published")
    if category == "adult":
        flags.append("adult_category_derived_from_room_label")
    line = PriceLine(id=id_, offer_id=offer_id, traveler_category=category, room_occupancy=occupancy,
                     age_min=int(age_match[1]) if age_match else None, age_max=int(age_match[2]) if age_match else None,
                     bed_requirement=bed, charge_basis=basis, components=components,
                     sharing_requirement="shared room" if occupancy == 2 else None,
                     original_label=label, source_ids=[source.id], quality_flags=flags)
    mapper.proof(line.id, "traveler_rules", label, source, f"$.tour_prices[{ordinal}].traveler_room_label", "derived",
                 "Room label identifies sharing/bed arrangement; unspecified age boundaries remain unknown")
    for i, c in enumerate(components):
        mapper.proof(c.id, "amount_decimal", raw_components[i], source, f"$.tour_prices[{ordinal}].components[{i}]",
                     "derived" if c.amount_decimal is not None else "ambiguous",
                     "Exact decimal normalization; explicitly stated toman amounts multiplied by 10 to IRR")
    return line


def policies(text):
    key = text_key(text)
    deposit = re.search(r"(?:پرداخت|پیش پرداخت)\s*(\d+(?:\.\d+)?)\s*[٪%]", key)
    passport = re.search(r"(?:پاسپورت|گذرنامه)\s*با\s*(\d+)\s*ماه", key)
    refundability = "non_refundable" if re.search(r"غیر\s*قابل\s*(?:استرداد|بازگشت)", key) else "unknown"
    documents = []
    if "مدارک مورد نیاز" in text:
        section = text.split("مدارک مورد نیاز", 1)[1].split("خدمات تور", 1)[0].lstrip(" :")
        documents = [item.strip(" -") for item in re.split(r"\s+-\s+", section) if item.strip(" -")]
    return (PaymentPolicy(deposit_percentage=float(deposit[1]) if deposit else None, original_text=text or None),
            Policies(refundability=refundability, passport_validity_months=int(passport[1]) if passport else None,
                     special_conditions=text or None, original_text=text or None, required_documents=documents))


def transport_from_rows(mapper, rows, source):
    segments = []
    for row in rows:
        text = row["text"] or ""
        airports = re.findall(r"\(([A-Z]{3})\)", text)
        airlines = loaded(row["airlines_json"], [])
        airline = next((a.get("name") for a in airlines if a.get("name")), None)
        duration = text_key(text)
        hours = re.search(r"(\d+)\s*ساعت", duration)
        minutes = re.search(r"(\d+)\s*دقیقه", duration)
        flight = re.search(r"شماره پرواز\s*:\s*([A-Za-z0-9-]+)", text.translate(DIGITS))
        direction = "outbound" if "رفت" in row["label"] else "inbound" if "برگشت" in row["label"] else "unknown"
        origin_city = text.split("فرودگاه", 1)[0].strip() if airports and "فرودگاه" in text else None
        destination_city = None
        if airline and airline in text and "فرودگاه" in text.split(airline, 1)[1]:
            destination_city = text.split(airline, 1)[1].split("فرودگاه", 1)[0].strip()
        origin = Location(code=airports[0], code_system="IATA", city=origin_city, name=origin_city, terminal_type="airport") if airports else None
        destination = Location(code=airports[1], code_system="IATA", city=destination_city, name=destination_city, terminal_type="airport") if len(airports) >= 2 else None
        segments.append(TransportSegment(id=mapper.id("segment", row["ordinal"]), sequence=row["ordinal"], direction=direction,
                                         mode="flight", origin=origin, destination=destination, operator=airline,
                                         service_number=flight[1] if flight else None,
                                         travel_class="ECONOMY" if "ECONOMY" in text else None,
                                         duration_minutes=int(hours[1]) * 60 + (int(minutes[1]) if minutes else 0) if hours else int(minutes[1]) if minutes else None,
                                         original_text=text))
    if not segments:
        return None
    option = TransportOption(**mapper.meta(mapper.id("transport", "published"), source), tour_id=mapper.tour_id,
                             segments=segments, quality_flags=["published_flight_details_are_not_live_inventory"])
    mapper.proof(option.id, "segments", rows, source, "$.tour_flight_segments", "derived")
    return option


def normalize_observation(raw, agency, version):
    mapper = Mapper(raw, agency, version)
    payload = raw.payload
    detail = payload.get("detail")
    members = payload.get("memberships", [])
    records = payload.get("listing_records", [])
    current_members = [m for m in members if m.get("category_status") == "complete"
                       and m.get("in_current_sitemap") == 1
                       and loaded(m.get("category_evidence_json"), {}).get("mode") == AVAILABILITY_MODE
                       and loaded(m.get("data_json"), {}).get("native_filter_checked") is True
                       and loaded(m.get("data_json"), {}).get("offered_now") is True
                       and availability_basis(loaded(m.get("data_json"), {}))]
    source = mapper.source(raw.reference.source_url, "detail_page" if detail else "archive", payload,
                           snapshot=payload.get("snapshot", {}).get("id"))
    flags = []
    excluded = [bool(m["excluded_by_page"]) for m in members]
    visibility = "mixed" if any(excluded) and not all(excluded) else "excluded" if excluded and all(excluded) else "visible" if excluded else "unlisted"
    route_records = [r for r in records if r.get("item_key") in {m.get("item_key") for m in current_members}] if current_members else records
    configs = [loaded(r["search_config_json"], {}) for r in route_records]
    origins, destinations = [], []
    for config in configs:
        for prefix, target in (("origin", origins), ("dest", destinations)):
            loc = config_location(config, prefix)
            if loc and loc.model_dump() not in [x.model_dump() for x in target]:
                target.append(loc)
    encoded_origins = []
    if not origins:
        for ordinal, record in enumerate(records):
            if record not in route_records:
                continue
            card = loaded(record.get("latest_data_json"), {})
            encoded = card.get("attributes", {}).get("data-pkg-source") or card.get("departure")
            if not isinstance(encoded, str):
                continue
            parts = encoded.split("|")
            if len(parts) != 9 or parts[8] not in ("is_all", "not_is_all"):
                continue
            config = {"origin-text": encoded, "origin-title": parts[0],
                      "origin-country-fa": parts[2], "origin-country-en": parts[3],
                      "origin-city-fa": parts[4], "origin-city-en": parts[5],
                      "origin-code": parts[6], "origin-country-code": parts[7]}
            location = config_location(config, "origin")
            if location and location.model_dump() not in [v.model_dump() for v in origins]:
                origins.append(location)
                encoded_origins.append((ordinal, encoded))
    info = loaded(detail.get("info_json"), []) if detail else []
    info_values = {x["label"]: x["value"] for x in info}
    title = detail.get("title") if detail else (records[0].get("title") if records else "")
    title_path = "$.detail.title" if detail else "$.listing_records[0].title"
    if not title or not title.strip():
        for ordinal, record in enumerate(records):
            candidate = record.get("title") or loaded(record.get("latest_data_json"), {}).get("title")
            if candidate and candidate.strip():
                title = candidate
                title_path = (f"$.listing_records[{ordinal}].title" if record.get("title")
                              else f"$.listing_records[{ordinal}].latest_data_json.title")
                break
        else:
            title = payload.get("page", {}).get("title") or ""
            title_path = "$.page.title"
    duration_text = info_values.get("تعداد شب و روز") or (loaded(records[0]["latest_data_json"], {}).get("duration") if records else "")
    duration = parse_duration(duration_text)
    conditions = detail.get("conditions", "") if detail else ""
    services = [Service(type="other", description=t, inclusion_status="included")
                for t in loaded(detail.get("inclusions_json"), []) if t] if detail else []
    if not services and conditions and "خدمات تور" in conditions:
        service_text = conditions.split("خدمات تور", 1)[1].lstrip(" :")
        services = [Service(type="other", description=s.strip(), inclusion_status="included")
                    for s in re.split(r"\s+-\s+", service_text) if s.strip(" -")]
    transport = transport_from_rows(mapper, payload.get("tour_flight_segments", []), source)
    if transport and not origins:
        outbound = sorted((s for s in transport.segments if s.direction == "outbound"), key=lambda s: s.sequence)
        origins = [outbound[0].origin] if outbound and outbound[0].origin else []
    if transport and not destinations:
        outbound = sorted((s for s in transport.segments if s.direction == "outbound"), key=lambda s: s.sequence)
        destinations = [outbound[-1].destination] if outbound and outbound[-1].destination else []
    if not origins:
        flags.append("origin_not_resolved")
    if not destinations:
        flags.append("destination_not_resolved")
    canonical = raw.reference.source_url if detail else next((r.get("item_url") for r in records if r.get("item_url")), None)
    product = TourProduct(**mapper.meta(mapper.tour_id, source), title=title, canonical_url=canonical,
                          source_tour_id=raw.reference.source_key, source_urls=sorted({raw.reference.source_url, *[m["seed_url"] for m in members]}),
                          summary=detail.get("itinerary") if detail else records[0]["subtitle"], description=conditions or None,
                          language=payload.get("page", {}).get("language") or "fa", origin_options=origins, destination_stops=destinations,
                          duration=duration, services=services, listing_visibility=visibility,
                          currently_offered=bool(current_members),
                          listing_checked_at=max((m.get("observed_at") or "" for m in current_members), default=None),
                          current_listing_urls=sorted({m["seed_url"] for m in current_members}),
                          publication_status="listed" if members else "archived", quality_flags=flags,
                          categories=sorted({m.get("category_title") or m["seed_url"] for m in members}),
                          images=[image for member in members for image in loaded(member["data_json"], {}).get("images", [])],
                          documents=loaded(detail.get("pdf_links_json"), []) if detail else [],
                          extra_attributes={"labeled_facts": info, "search_configurations": configs, "listing_kind": raw.reference.source_kind})
    mapper.proof(product.id, "title", title, source, title_path)
    mapper.proof(product.id, "currently_offered", members, source, "$.memberships", "derived")
    mapper.proof(product.id, "duration", duration_text, source, "$.detail.info_json", "derived")
    mapper.proof(product.id, "origin_options", configs or payload.get("tour_flight_segments", []), source,
                 "$.listing_records.search_config_json", "derived")
    for ordinal, encoded in encoded_origins:
        mapper.proof(product.id, "origin_options", encoded, source,
                     f"$.listing_records[{ordinal}].latest_data_json.attributes.data-pkg-source", "derived",
                     "Explicit source airport/city token positions; no title-based inference")
    mapper.proof(product.id, "destination_stops", configs or payload.get("tour_flight_segments", []), source,
                 "$.listing_records.search_config_json", "derived")
    mapper.proof(product.id, "services", loaded(detail.get("inclusions_json"), []) if detail else [], source, "$.detail.inclusions_json")
    for ordinal, day in enumerate(payload.get('tour_itinerary_days', [])):
        product.itinerary.append(ItineraryItem(sequence=ordinal, title=day.get('title') or None,
                                              description=day.get('description') or None))
        mapper.proof(product.id, f'itinerary[{ordinal}]', day, source, f'$.tour_itinerary_days[{ordinal}]')

    variants, departures, hotels, accommodation, offers = [], [], [], [], []
    schedule, starts = parse_dates(info_values.get("تاریخ شروع تور", ""))
    if current_members:
        current_cards = [loaded(m.get("data_json"), {}) for m in current_members]
        flexible = any(c.get("availability_basis") in {"flexible_date_search", "individual_package"} for c in current_cards)
        schedules = [published_schedule(c) for c in current_cards]
        fixed = [d for kind, values in schedules if kind == "fixed" for d in values]
        windows = [d for kind, values in schedules if kind == "window" for d in values]
        if flexible:
            schedule, starts = "user_selected", [None]
        elif fixed:
            schedule, starts = "fixed", list({d.iso_date: d for d in fixed}.values())
        elif windows:
            schedule, starts = "window", windows
    if not detail and raw.reference.source_kind == "dated_search":
        schedule = "user_selected"
    if schedule == "window":
        starts_for_departures = [None]
    else:
        starts_for_departures = starts
    for i, start in enumerate(starts_for_departures):
        end = None
        if start and start.iso_date and duration.nights is not None:
            end = DateSpec(original_calendar="gregorian", iso_date=(date.fromisoformat(start.iso_date) + timedelta(days=duration.nights)).isoformat(),
                           precision="day", year_known=True, value_status="derived", conversion_method="start + stated nights")
        dep = DepartureOption(**mapper.meta(mapper.id("departure", i), source), tour_id=product.id, schedule_type=schedule,
                              start=start, end=end, duration=duration, start_window=starts if schedule == "window" else [],
                              date_selection_required=True if schedule == "user_selected" else None,
                              end_date_derivation="start + stated nights; travel times unknown" if end else None)
        departures.append(dep)
        mapper.proof(dep.id, "start", [loaded(m.get("data_json"), {}).get("tags") for m in current_members] if current_members else info_values.get("تاریخ شروع تور"), source,
                     "$.memberships.data_json.tags" if current_members else "$.detail.info_json", "derived" if start and start.iso_date else "ambiguous")
        if end:
            mapper.proof(dep.id, "end", {"start": start.iso_date, "nights": duration.nights}, source, "$.detail.info_json", "derived", "Arrival/check-out date arithmetic; flight times not provided")

    attributes = {row["hotel_ordinal"]: loaded(row["attributes_json"], {}) for row in payload.get("tour_hotel_attributes", [])}
    hotel_by_name = defaultdict(list)
    accommodation_by_hotel = {}
    stays_by_price_group = defaultdict(list)
    accommodation_by_price_group = {}
    fixed_groups = defaultdict(list)
    for row in payload.get('tour_hotels', []):
        attrs = attributes.get(row['ordinal'], {})
        if attrs.get('priceGroupScope') == 'fixed_package':
            fixed_groups[attrs.get('priceGroupOrdinal')].append(attrs)
    valid_fixed_groups = {group for group, members in fixed_groups.items()
                          if group is not None and all(m.get('priceGroupExpectedCount') == len(members) for m in members)}
    hotel_records = []
    for row in payload.get("tour_hotels", []):
        attrs = attributes.get(row["ordinal"], {})
        hotel_members = attrs.get("priceGroupMembers", [])
        group = attrs.get("priceGroupOrdinal")
        if attrs.get('priceGroupScope') == 'fixed_package' and group not in valid_fixed_groups:
            group = None
        if hotel_members and len(hotel_members) != attrs.get("priceGroupMemberCount", len(hotel_members)):
            group = None
        if hotel_members:
            for i, member in enumerate(hotel_members):
                individual = {k:v for k,v in attrs.items() if k not in {"id","city","stars","hotelName","priceGroupMembers","roomService","roomServices"}}
                individual.update(member["attributes"])
                member_row = {**row, "ordinal": f"{row['ordinal']}:member:{i}", "name": member['name'],
                              "description": member['description'], "links_json": json.dumps(member['links']),
                              "images_json": json.dumps(member['images'])}
                hotel_records.append((member_row, individual, group,
                                      f"$.tour_hotel_attributes[{row['ordinal']}].attributes_json.priceGroupMembers[{i}]"))
        else:
            hotel_records.append((row,attrs,group if attrs.get('priceGroupMemberCount',1)==1 else None,
                                  f"$.tour_hotel_attributes[{row['ordinal']}].attributes_json"))
    for row, attrs, price_group, hotel_path in hotel_records:
        stars = attrs.get("stars")
        try:
            stars = float(stars) if stars is not None and 0 <= float(stars) <= 5 else None
        except ValueError:
            stars = None
        hotel_location = Location(city=attrs["city"], name=attrs["city"]) if attrs.get("city") else None
        alias_sources = []
        for alias in payload.get("location_aliases", []):
            translated = config_location(alias["config"], alias["prefix"])
            if hotel_location and translated and any(text_key(attrs["city"]) == text_key(n) for n in translated.names_by_language.values()):
                hotel_location.names_by_language.update(translated.names_by_language)
                alias_sources.append(mapper.source(alias["source_url"] or raw.reference.source_url, "category_card", alias))
        hotel = Hotel(**mapper.meta(mapper.id("hotel", row["ordinal"], row["name"]), source), name=row["name"] or "Unknown hotel",
                      source_hotel_id=str(attrs["id"]) if attrs.get("id") else None,
                      location=hotel_location,
                      star_rating=stars, star_rating_source="agency hotel attributes" if stars is not None else None,
                      description=row["description"], images=loaded(row["images_json"], []),
                      extra_attributes={"hotel_attributes": attrs, "links": loaded(row["links_json"], [])})
        hotels.append(hotel)
        for alias_source in alias_sources:
            hotel.source_ids.append(alias_source.id)
            mapper.proof(hotel.id, "location.names_by_language", alias_source.raw_payload["config"], alias_source, "$.config", "derived",
                         "Exact published city-name match supplies bilingual labels; no airport/country association is inferred")
        hotel_by_name[text_key(row["name"])].append(hotel.id)
        stay_duration = parse_duration(row["description"])
        meals = {name: True if attrs[key] == "T" else False if attrs[key] == "F" else None
                 for name, key in (("breakfast", "breakfast"), ("lunch", "lunch")) if key in attrs}
        option = AccommodationOption(**mapper.meta(mapper.id("accommodation", hotel.id), source), tour_id=product.id,
                                     stay_items=[StayItem(hotel_id=hotel.id, nights=stay_duration.nights,
                                                         meal_plan=attrs.get("roomService") or attrs.get("roomServices"), meals=meals)],
                                     selection_mode="choice")
        accommodation.append(option)
        accommodation_by_hotel[hotel.id] = option.id
        if price_group is not None:
            stays_by_price_group[price_group].extend(option.stay_items)
        attribute_path = hotel_path + (".attributes" if ":member:" in str(row['ordinal']) else "")
        mapper.proof(hotel.id, "star_rating", attrs.get("stars"), source, attribute_path + ".stars", "derived")
        mapper.proof(hotel.id, "location", attrs.get("city"), source, attribute_path + ".city")
        mapper.proof(option.id, "stay_items", {"description": row["description"], "attributes": attrs}, source, hotel_path, "derived")

    # Source price-card boundaries distinguish repeated names and multi-city combinations.
    for group, stays in stays_by_price_group.items():
        if len(stays)==1:
            accommodation_by_price_group[group] = accommodation_by_hotel[stays[0].hotel_id]
            if group in valid_fixed_groups:
                next(a for a in accommodation if a.id == accommodation_by_price_group[group]).selection_mode = 'fixed'
        else:
            individual_ids = {accommodation_by_hotel[s.hotel_id] for s in stays}
            accommodation[:] = [a for a in accommodation if a.id not in individual_ids]
            mapper.evidence[:] = [e for e in mapper.evidence if e.entity_id not in individual_ids]
            for stay in stays:
                accommodation_by_hotel.pop(stay.hotel_id,None)
            option = AccommodationOption(**mapper.meta(mapper.id('accommodation','price_card',group),source),
                                         tour_id=product.id,stay_items=stays,selection_mode='fixed' if group in valid_fixed_groups else 'choice')
            accommodation.append(option)
            accommodation_by_price_group[group] = option.id
            mapper.proof(option.id,'stay_items',{'price_card_ordinal':group,'hotel_ids':[s.hotel_id for s in stays]},
                         source,'$.tour_hotel_attributes', 'derived',
                         'Explicit fixed package hotel section shares this package table' if group in valid_fixed_groups else 'Ordered rendered hotel blocks share this source price card')

    payment, policy = policies(conditions)
    groups = defaultdict(list)
    for row in payload.get("tour_prices", []):
        components = loaded(row["components_json"], [])
        hotel_names = {text_key(c["hotel_name"]) for c in components if c.get("hotel_name")}
        card_groups = {c['hotel_group_ordinal'] for c in components if c.get('hotel_group_ordinal') is not None}
        if card_groups:
            associated = accommodation_by_price_group.get(next(iter(card_groups))) if len(card_groups)==1 and all(c.get('hotel_group_ordinal') in card_groups for c in components) else None
        else:
            ids = hotel_by_name[next(iter(hotel_names))] if len(hotel_names) == 1 else []
            associated = accommodation_by_hotel.get(ids[0]) if len(ids)==1 else None
        groups[associated].append(row)
        if hotel_names and not associated:
            product.quality_flags.append("hotel_price_association_ambiguous")
    for selected_accommodation, rows in groups.items():
        offer_id = mapper.id("offer", "detail", selected_accommodation or "unspecified_accommodation")
        lines = [traveler_line(mapper, offer_id, row["ordinal"], row, source) for row in rows]
        infant = re.search(r"کودک\s*زیر\s*(\d+)\s*سال\s*([\d/,٬]+)\s*تومان", conditions.translate(DIGITS))
        if infant:
            raw_amount = infant[2]
            normalized_amount = raw_amount.replace("/", ",") if re.fullmatch(r"\d{1,3}(?:/\d{3})+", raw_amount) else raw_amount
            component = money_component(mapper.id("component", offer_id, "infant_policy"),
                                        {"amount_text": normalized_amount, "unit": "تومان"}, source_ids=[source.id], charge_basis="per_person")
            component.original_amount_text = raw_amount
            line = PriceLine(id=mapper.id("price_line", offer_id, "infant_policy"), offer_id=offer_id,
                             traveler_category="infant", age_min=0, age_min_inclusive=True,
                             age_max=int(infant[1]), age_max_inclusive=False, charge_basis="per_person",
                             original_label=infant[0], components=[component], source_ids=[source.id])
            lines.append(line)
            mapper.proof(line.id, "traveler_rules", infant[0], source, "$.detail.conditions", "derived", "Explicit under-age policy; category mapped to infant")
            mapper.proof(component.id, "amount_decimal", infant[0], source, "$.detail.conditions", "derived", "Slash-separated groups of exactly three digits with explicit toman unit; convert toman to IRR")
        variant_id = mapper.id("variant", selected_accommodation or "published")
        variant = TourVariant(**mapper.meta(variant_id, source), tour_id=product.id, duration=duration,
                              departure_ids=[d.id for d in departures],
                              accommodation_option_ids=[selected_accommodation] if selected_accommodation else [],
                              transport_option_ids=[transport.id] if transport else [], configuration_status="published")
        variants.append(variant)
        offer = Offer(**mapper.meta(offer_id, source), tour_id=product.id, variant_id=variant_id,
                      accommodation_option_id=selected_accommodation, transport_option_id=transport.id if transport else None,
                      departure_ids=[d.id for d in departures], departure_scope="specified" if any(d.start and d.start.iso_date for d in departures) else "unknown",
                      price_lines=lines, price_kind="indicative", advertised_price_text=" | ".join(r["original_text"] for r in rows),
                      price_observed_at=source.observed_at, pricing_conditions=conditions or None,
                      booking_url=raw.reference.source_url, booking_method="contact_agency", payment_policy=payment, policies=policy,
                      requires_confirmation=True, services=services,
                      quality_flags=["advertised_rates_require_confirmation", "date_applicability_requires_confirmation"])
        if not selected_accommodation and hotels:
            offer.quality_flags.append("accommodation_not_bound_to_price")
        offers.append(offer)
        if selected_accommodation:
            mapper.proof(offer.id,'accommodation_option_id',[loaded(r['components_json'],[]) for r in rows],source,
                         '$.tour_prices','derived','Explicit fixed package hotel section and complete membership' if selected_accommodation in
                         {accommodation_by_price_group[g] for g in valid_fixed_groups if g in accommodation_by_price_group}
                         else 'Exact source card identity or unambiguous legacy hotel-name match')
        mapper.proof(offer.id, "policies", conditions, source, "$.detail.conditions", "derived")
        mapper.proof(offer.id, "payment_policy", conditions, source, "$.detail.conditions", "derived")

    # Preserve every category occurrence as an advertised offer observation.
    # This deliberately keeps inconsistent prices and hidden-card membership.
    for member in members:
        card = loaded(member["data_json"], {})
        card_source = mapper.source(member["seed_url"], "category_card", {"membership": member, "card": card}, member.get("observed_at"))
        product.source_ids.append(card_source.id)
        offer_id = mapper.id("offer", "card", member["seed_url"], member["ordinal"])
        components = []
        for i, price in enumerate(card.get("prices", [])):
            display = price.get("display", "")
            unit = None if price.get("unit_conflict") else price.get("unit") or next((u for u in ("تومان", "ریال", "یورو", "دلار", "درهم") if u in display), None)
            raw_money = {"amount_text": price.get("amount_text"), "text": display, "unit": unit}
            component = money_component(mapper.id("component", offer_id, i), raw_money, source_ids=[card_source.id])
            components.append(component)
            mapper.proof(component.id, "amount_decimal", price, card_source, f"$.card.prices[{i}]", "derived" if component.amount_status == "known" else "ambiguous")
        labels = [p.get("label") or "" for p in card.get("prices", [])]
        kind = ("from" if any("شروع قیمت از" in label for label in labels) else "indicative") if any(c.amount_status == "known" for c in components) else "quote_required"
        rate_context = " · ".join(filter(None, ["فهرست منتشرکننده: " + member["category_title"] if member.get("category_title") else None,
                                              "برچسب نرخ در منبع: " + " / ".join(dict.fromkeys(filter(None, labels))) if any(labels) else None]))
        offers.append(Offer(**mapper.meta(offer_id, card_source), tour_id=product.id, price_kind=kind,
                            price_components=components, advertised_price_text=" | ".join(p.get("display", "") for p in card.get("prices", [])),
                            price_observed_at=card_source.observed_at, booking_url=member["seed_url"],
                            pricing_conditions=rate_context or None,
                            booking_method="date_search" if raw.reference.source_kind == "dated_search" else "contact_agency",
                            quality_flags=["advertised_card_price_has_unspecified_traveler_context"] + (["excluded_by_source_page"] if member["excluded_by_page"] or (
                                loaded(member.get("category_evidence_json"), {}).get("mode") == AVAILABILITY_MODE
                                and member not in current_members) else []),
                            extra_attributes={"item_key": member["item_key"], "excluded_by_page": bool(member["excluded_by_page"]),
                                              "source_category": member["seed_url"], "source_ordinal": member["ordinal"], "price_labels": labels,
                                              "card_attributes": card.get("attributes", {})}))
        mapper.proof(offer_id, "listing_visibility", member["excluded_by_page"], card_source, "$.membership.excluded_by_page")
    if not offers:
        offer_id = mapper.id("offer", "unpriced")
        offers.append(Offer(**mapper.meta(offer_id, source), tour_id=product.id, price_kind="quote_required", booking_url=raw.reference.source_url,
                            pricing_conditions=conditions or None, payment_policy=payment, policies=policy))
    # Ordered tour stays outrank the arrival airport of a connecting flight.
    # Prefer the current card subtitle over potentially older detail text.
    route_candidates = [(loaded(m.get("data_json"), {}).get("subtitle"), "$.memberships.data_json.subtitle") for m in current_members]
    route_candidates += [(detail.get("itinerary") if detail else None, "$.detail.itinerary")]
    route_candidates += [(r.get("subtitle"), f"$.listing_records[{i}].subtitle") for i, r in enumerate(records)]
    for itinerary, path in route_candidates:
        stops = itinerary_locations(itinerary)
        if stops:
            product.destination_stops = stops
            product.route_order_known = True
            product.quality_flags = [flag for flag in product.quality_flags if flag != "destination_not_resolved"]
            mapper.proof(product.id, "destination_stops", itinerary, source, path, "derived",
                         "Explicit nights/destination clauses in source order; flight connections are not tour stops")
            break
    if len(product.destination_stops) == 1:
        product.route_order_known = True
    if transport:
        inbound = sorted((segment for segment in transport.segments if segment.direction == "inbound"), key=lambda segment: segment.sequence)
        if inbound and inbound[-1].destination:
            product.return_destination = inbound[-1].destination
            mapper.proof(product.id, "return_destination", payload.get("tour_flight_segments", []), source, "$.tour_flight_segments", "derived", "Last explicitly published inbound flight destination")

    # Any authoritative hotel city can fill a missing destination without title guessing.
    if not product.destination_stops:
        seen_cities = set()
        for hotel in hotels:
            if hotel.location and hotel.location.city and text_key(hotel.location.city) not in seen_cities:
                seen_cities.add(text_key(hotel.location.city))
                product.destination_stops.append(hotel.location)
        if product.destination_stops:
            product.route_order_known = False
            product.quality_flags.append("destination_from_hotel_city_route_order_unknown")
            product.quality_flags = [f for f in product.quality_flags if f != "destination_not_resolved"]
            mapper.proof(product.id, "destination_stops", [h.location.model_dump() for h in hotels if h.location], source, "$.tour_hotel_attributes.city", "derived")
    product.source_ids = list(dict.fromkeys(product.source_ids))
    return NormalizedTourBundle(agency=agency, product=product, variants=variants, departures=departures,
                                hotels=hotels, accommodation_options=accommodation,
                                transport_options=[transport] if transport else [], offers=offers,
                                sources=mapper.sources, evidence=mapper.evidence)

"""Incremental safe offer search facts. Raw source payloads never enter this table."""
import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from importlib import import_module

import jdatetime
from travel_crawlers.core import places
from travel_crawlers.normalization import text_key
from travel_crawlers import registry

VERSION = 'offer-search-12'
SCHEMA = '''
CREATE TABLE IF NOT EXISTS offer_search(
 result_id TEXT PRIMARY KEY,tour_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
 family_id TEXT NOT NULL,hotel_key TEXT,accommodation_key TEXT,hotel_name_key TEXT,board_key TEXT,
 agency_id TEXT NOT NULL,qualified INTEGER NOT NULL,checked REAL,valid_until REAL,
 origin_id TEXT,route_complete INTEGER,nights INTEGER,days INTEGER,bucket TEXT,trip_kind TEXT,
 price_irr TEXT,price_sort REAL,price_kind TEXT,stars REAL,availability TEXT,search_text TEXT,
 departure_sort TEXT,payload_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS offer_search_current ON offer_search(qualified,agency_id,checked,valid_until);
CREATE INDEX IF NOT EXISTS offer_search_tour ON offer_search(tour_id);
CREATE INDEX IF NOT EXISTS offer_search_family ON offer_search(agency_id,family_id);
CREATE INDEX IF NOT EXISTS offer_search_origin ON offer_search(origin_id);
CREATE INDEX IF NOT EXISTS offer_search_price ON offer_search(price_sort);
CREATE TABLE IF NOT EXISTS offer_search_values(
 result_id TEXT NOT NULL REFERENCES offer_search(result_id) ON DELETE CASCADE,
 facet TEXT NOT NULL,value TEXT NOT NULL,PRIMARY KEY(result_id,facet,value));
CREATE INDEX IF NOT EXISTS offer_search_value ON offer_search_values(facet,value,result_id);
CREATE TABLE IF NOT EXISTS offer_search_dates(
 result_id TEXT NOT NULL REFERENCES offer_search(result_id) ON DELETE CASCADE,
 ordinal INTEGER NOT NULL,kind TEXT,start TEXT,end TEXT,valid_until REAL,
 PRIMARY KEY(result_id,ordinal));
CREATE INDEX IF NOT EXISTS offer_search_date ON offer_search_dates(start,end,result_id);
CREATE TABLE IF NOT EXISTS search_agency_state(agency_id TEXT PRIMARY KEY,status TEXT NOT NULL);
'''


def timestamp(value):
    try:
        d = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return d.timestamp() if d.tzinfo else None
    except (ValueError, AttributeError, TypeError):
        return None


def jalali(value):
    if not value:
        return None
    d = jdatetime.date.fromgregorian(date=date.fromisoformat(value))
    return dict(y=d.year, m=d.month, d=d.day,
                month_name=('فروردین اردیبهشت خرداد تیر مرداد شهریور مهر آبان آذر دی بهمن اسفند'.split())[d.month-1])


def duration_fact(bundle, offer, departures):
    variant = next((v for v in bundle.variants if v.id == offer.variant_id), None)
    # The variant/departure may override only explicit values, never erase product facts.
    sources = [bundle.product.duration, *([variant.duration] if variant else []),
               *([departures[0].duration] if len(departures) == 1 else [])]
    nights = days = flexible = label = None
    for d in sources:
        if d.nights is not None: nights = d.nights
        if d.days is not None: days = d.days
        if d.flexible is not None: flexible = d.flexible
        if d.original_text: label = d.original_text
    # Dalahoo explicitly marks half-day executions and zero overnights; display
    # original label alongside the one-calendar-day bucket.
    if nights == 0 and days is None and bundle.product.agency_id == 'dalahoo':
        if 'نیم روزه' in text_key(bundle.product.summary or '') or 'یک روزه' in text_key(bundle.product.summary or ''):
            days = 1
    bucket = ('flexible' if flexible else 'day_trip' if nights == 0 and days == 1 else
              '1-3_nights' if nights is not None and 1 <= nights <= 3 else
              '4-7_nights' if nights is not None and 4 <= nights <= 7 else
              '8+_nights' if nights is not None and nights >= 8 else 'unknown')
    return dict(nights=nights, days=days, flexible=flexible, label=label, bucket=bucket)


def date_facts(departures):
    rows = []
    for d in departures:
        if d.availability_status in ('sold_out', 'expired'):
            continue
        start = d.start.iso_date if d.start else None
        end = d.end.iso_date if d.end else None
        starts = [x.iso_date for x in d.start_window if x.iso_date]
        ends = [x.iso_date for x in d.end_window if x.iso_date]
        kind = 'on_request' if d.schedule_type in ('on_request','user_selected') else d.schedule_type if d.schedule_type in ('fixed','window') else 'unknown'
        if kind == 'window':
            start = min(starts) if starts else start
            end = max(ends or starts) if ends or starts else end
        expires = None
        boundary = (end or start) if kind == 'window' else start
        if boundary:
            expires = datetime.combine(date.fromisoformat(boundary) + timedelta(days=1),datetime.min.time(),timezone.utc).timestamp()
        if kind == 'fixed' and timestamp(d.start_datetime) is not None:
            expires = timestamp(d.start_datetime)
        rows.append(dict(id=d.id,kind=kind,start=start,end=end,start_jalali=jalali(start),end_jalali=jalali(end),
                         valid_until=expires, start_datetime=d.start_datetime, end_derivation=d.end_date_derivation))
    return sorted(rows,key=lambda d:(d['start'] is None,d['start'] or '',d['id']))


def price_fact(offer, adapter):
    candidates = [l for l in offer.price_lines if l.charge_basis == 'per_person' and
                  (l.traveler_category == 'adult' or adapter.base_line(l))]
    preferred = [l for l in candidates if l.room_occupancy == 2]
    candidates = preferred or [l for l in candidates if l.room_occupancy is None]
    # Different unexplained base lines are ambiguous; never pick cheapest arbitrarily.
    amounts = []
    for line in candidates:
        parts = [p for p in line.components if p.component_type != 'discount' and
                 p.mandatory is not False and not p.included_in_displayed_total]
        base = [p for p in parts if p.amount_status == 'known' and p.amount_decimal is not None and
                p.charge_basis == 'per_person']
        # A known airfare estimate is not the adult base land/package amount.
        base = [p for p in base if p.component_type not in ('flight','airfare')]
        totals = {}
        for part in base:
            totals[part.currency_code] = totals.get(part.currency_code, Decimal(0)) + Decimal(part.amount_decimal)
        amounts.append((line,totals))
    unique = {tuple(sorted((c,format(a,'f')) for c,a in v.items())) for _,v in amounts}
    line, totals = amounts[0] if len(unique)==1 and amounts else (None,{})
    allparts = [*offer.price_components, *([p for p in line.components] if line else [])]
    mandatory_currencies = {p.currency_code for p in allparts if p.mandatory is not False and
                            not p.included_in_displayed_total and p.amount_status == 'known'}
    comparable = totals.get('IRR') if set(totals)=={'IRR'} and not (mandatory_currencies-{'IRR'}) else None
    original = dict(amount=format(next(iter(totals.values())),'f'),currency=next(iter(totals))) if len(totals)==1 else None
    display_line=line
    if original is None:
        # A single source-labelled base can be displayed without pretending it
        # is a comparable per-person price. Never select among alternative bases.
        bases=[(l,p) for l in offer.price_lines if l.room_occupancy in (None,2) for p in l.components
               if p.component_type in ('tour_product','package_base','package') and
               p.amount_status=='known' and p.amount_decimal is not None and p.currency_code]
        if len(bases)==1:
            display_line,part=bases[0]
            original=dict(amount=part.amount_decimal,currency=part.currency_code)
    kind = offer.price_kind if offer.price_kind in ('exact','from','indicative','quote_required') else 'quote_required'
    extras = [p for p in offer.price_components if p.mandatory is not False and
              not p.included_in_displayed_total]
    extras.extend(p for p in (line.components if line else []) if p.mandatory is not False and
                  not p.included_in_displayed_total and
                  (p.amount_status != 'known' or p.component_type in ('flight','airfare')))
    gaps = [dict(type=p.component_type, amount=p.amount_decimal, currency=p.currency_code,
                 status=p.amount_status, basis=p.charge_basis, conditions=p.conditions)
            for p in extras]
    if kind == 'exact' and (gaps or offer.price_completeness == 'partial'):
        kind = 'indicative'
    currency_order={'IRR':0,'USD':1,'EUR':2}
    ordered_totals=sorted(totals.items(),key=lambda item:(currency_order.get(item[0],99),item[0]))
    return dict(kind=kind, per_person_irr=format(comparable,'f') if comparable is not None else None,
                original=original,basis=(display_line.original_label or 'قیمت هر نفر') if display_line else offer.advertised_price_text,
                completeness=offer.price_completeness, requires_confirmation=offer.requires_confirmation,
                additional_costs=gaps,components=[dict(amount=format(a,'f'),currency=c) for c,a in ordered_totals])


def safe_image(images):
    from urllib.parse import urlsplit
    for image in images:
        url = image.get('url') or image.get('src')
        if not isinstance(url,str):continue
        p=urlsplit(url)
        if p.scheme=='https' and p.hostname and not p.username and not p.password and not p.query:
            alt=(image.get('alt') or '').casefold()
            generic=(p.path.casefold().endswith(('/economy-flight.jpg','/defaultairline1.jpg')) or
                     '/images/airlines/' in p.path.casefold() or 'default tahagasht airline' in alt)
            return dict(url=url,width=image.get('width'),height=image.get('height'),generic=generic)
    return None


def offer_fact(bundle, offer):
    from travel_crawlers.service import offer_origins, offer_departures
    spec = registry.tours_agency(bundle.agency.id)
    if not spec.search_adapter or not spec.name_fa:
        raise ValueError('Tours registration needs search_adapter and name_fa')
    adapter = import_module(spec.search_adapter)
    product = bundle.product
    departures = offer_departures(bundle,[offer])
    origins = offer_origins(offer,product)
    resolved = [places.city(l) or adapter.origin_city(l) for l in origins]
    identities = {p['id'] for p in resolved if p}
    origin = next((p for p in resolved if p),None) if len(identities)==1 and all(resolved) else None
    meeting = origins[0].address or (origins[0].name if not origins[0].city else None) if len(origins)==1 else None
    stops = []
    destinations = set()
    regions=adapter.visited_regions(bundle) if hasattr(adapter,'visited_regions') else []
    context_regions=[r['id'] for r in regions]
    for region in regions:
        destinations.update(places.ancestors(places.BY_ID[region['id']]))
    for location in product.destination_stops:
        matches=places.stop_candidates(location,bundle.agency.id,product.source_tour_id,context_regions)
        p=matches[0] if len(matches)==1 else None
        reason='resolved' if p else 'ambiguous' if len(matches)>1 else adapter.unresolved_reason(location) if hasattr(adapter,'unresolved_reason') else 'unresolved'
        country = 'place:' + location.country_code.lower() if location.country_code else None
        if p:destinations.update(places.ancestors(p))
        if country in places.BY_ID:destinations.add(country)
        stops.append(dict(id=p['id'] if p else None,name_fa=location.name or location.city or (p['name_fa'] if p else location.code),
                          resolved=bool(p),country_code=location.country_code or (p.get('country_code') if p else None),
                          province=p.get('region') if p else location.region,resolution_status=reason,
                          resolution_evidence=p.get('provenance') if p else None))
    stay = next((a for a in bundle.accommodation_options if a.id==offer.accommodation_option_id),None)
    stays = stay.stay_items if stay else []
    hotels = [h for s in stays for h in bundle.hotels if h.id==s.hotel_id]
    selected_transport=next((t for t in bundle.transport_options if t.id==offer.transport_option_id),None)
    modes = sorted({s.mode for t in bundle.transport_options if t.id==offer.transport_option_id for s in t.segments if s.mode not in ('unknown','other')})
    if hasattr(adapter, 'transport_modes'):
        modes = adapter.transport_modes(bundle, offer, modes)
    meals = sorted({s.meal_plan for s in stays if s.meal_plan})
    stars = min((h.star_rating for h in hotels),default=None) if hotels and all(h.star_rating is not None for h in hotels) else None
    dur = duration_fact(bundle,offer,departures)
    dates = date_facts(departures)
    # An unscoped offer can inherit only a uniformly flexible product schedule.
    # A fixed or mixed schedule has no evidenced offer ownership here.
    if (not dates and offer.departure_scope == 'unknown' and bundle.departures and
            all(d.schedule_type in ('on_request','user_selected') for d in bundle.departures)):
        dates = date_facts(bundle.departures)
    price = price_fact(offer,adapter)
    return_to = None
    if product.return_destination and origin:
        p = places.city(product.return_destination)
        if p:return_to = p['id']==origin['id']
    status = offer.availability_status if offer.availability_status in ('available','limited','sold_out','on_request') else 'unknown'
    capabilities = bundle.product.extra_attributes.get('search_configurations')
    hotel_identity='|'.join(h.source_hotel_id or h.id for h in hotels)
    hotel_key=(product.id+':hotel:'+hotel_identity) if hotels else None
    room_labels=list(dict.fromkeys(x for s in stays for room in s.room_options for x in (room.name,room.room_type) if x))
    board_labels=list(dict.fromkeys(x for s in stays for x in (s.meal_plan_description,s.meal_plan) if x))
    accommodation_key=(product.id+':accommodation:'+hotel_identity+':'+text_key('|'.join(room_labels+board_labels))) if stay else 'offer:'+offer.id
    accommodation=dict(key=accommodation_key,hotel_key=hotel_key,
        name_fa='، '.join(h.name for h in hotels) if hotels else offer.extra_attributes.get('display_label') or 'پیشنهاد سفر',
        stars=stars,area=next((h.location.address or h.location.region or h.location.city for h in hotels if h.location),None),
        board='، '.join(board_labels) or None,room='، '.join(room_labels) or None)
    transport_details=[dict(direction=s.direction,mode=s.mode,operator=s.operator or s.marketing_carrier,
        service_number=s.service_number,departure_datetime=s.departure_datetime,arrival_datetime=s.arrival_datetime)
        for s in (selected_transport.segments if selected_transport else [])]
    party_price_lines=[]
    for line in offer.price_lines:
        if line.charge_basis!='per_person':continue
        components=[dict(amount=p.amount_decimal,currency=p.currency_code) for p in line.components
            if p.amount_status=='known' and p.amount_decimal is not None and p.currency_code in ('IRR','USD','EUR')
            and p.mandatory is not False and not p.included_in_displayed_total and p.component_type!='discount']
        if components:
            party_price_lines.append(dict(id=line.id,label=line.original_label,traveler_category=line.traveler_category,
                age_min=line.age_min,age_max=line.age_max,bed_requirement=line.bed_requirement,
                room_occupancy=line.room_occupancy,quantity_constraints=line.quantity_constraints,
                components=components))
    fact = dict(result_id=offer.id,tour_id=product.id,offer_id=offer.id,
                agency=dict(id=bundle.agency.id,name_fa=spec.name_fa),
                title=product.title,image=safe_image(product.images),
                offer_label=offer.extra_attributes.get('display_label'),
                trip_kind=adapter.trip_kind(bundle,dur,departures,modes,stays),
                route=dict(origin=dict(city=places.public(origin) if origin else None,meeting_point=meeting,
                           resolution_evidence=adapter.origin_evidence(origins[0]) if len(origins)==1 and hasattr(adapter,'origin_evidence') else None),
                           origin_alternatives=[dict(city=places.public(p) if p else None,meeting_point=l.address) for l,p in zip(origins,resolved)] if len(origins)>1 else [],
                           stops=stops,visited_regions=regions,return_to_origin=return_to,order_known=product.route_order_known),
                date={k:v for k,v in dates[0].items() if k!='valid_until'} if dates else dict(kind='unknown',start=None,end=None,start_jalali=None,end_jalali=None),
                dates=[{k:v for k,v in d.items() if k!='valid_until'} for d in dates],
                duration=dur,transport_modes=modes,
                hotel=dict(name_fa=hotels[0].name,stars=hotels[0].star_rating) if len(hotels)==1 else None,
                hotels=[dict(name_fa=h.name,stars=h.star_rating) for h in hotels],
                accommodation=accommodation,transport_details=transport_details,party_price_lines=party_price_lines,
                meal_plan=meals[0] if len(meals)==1 else None,meal_plans=meals,
                price={**price,'observed_at':offer.price_observed_at or offer.observed_at},
                availability=dict(status=status,checked_at=offer.availability_checked_at or (offer.observed_at if status!='unknown' else None),
                                  remaining_capacity=offer.capacity),
                booking=dict(method=offer.booking_method,channel=offer.extra_attributes.get('booking_channel'),
                             requires_confirmation=offer.requires_confirmation),
                freshness=dict(listing_checked_at=product.listing_checked_at),
                capabilities=dict(live_quote=bool(adapter.FILTERS.get('live_quote') and any(
                    c.get('tour-package-search')=='1' and c.get('origin-code') and c.get('dest-code')
                    for c in (capabilities or [])))),
                source_url=product.canonical_url or next(iter(product.current_listing_urls),None))
    boundaries = [d['valid_until'] for d in dates]
    until = max(boundaries) if boundaries and all(v is not None for v in boundaries) else None
    all_dates = date_facts(bundle.departures)
    all_bounds = [d['valid_until'] for d in all_dates]
    if all_bounds and all(v is not None for v in all_bounds):
        product_until = max(all_bounds)
        until = min(until,product_until) if until is not None else product_until
    valid_bound = True
    if offer.valid_until:
        bound = timestamp(offer.valid_until)
        if bound is None:
            try:
                day = datetime.fromisoformat(offer.valid_until).date()
                bound = datetime.combine(day + timedelta(days=1),datetime.min.time(),timezone.utc).timestamp()
            except ValueError:
                valid_bound = False
        if bound is not None:
            until = min(until,bound) if until is not None else bound
    qualified = product.currently_offered is True and bool(product.current_listing_urls) and offer.availability_status not in ('sold_out','expired') and 'excluded_by_source_page' not in offer.quality_flags
    qualified = qualified and valid_bound
    # A specified empty/closed schedule cannot inherit another offer's dates.
    if offer.departure_scope=='specified' and offer.departure_ids and not dates:qualified=False
    values={'destinations':destinations,'transport_modes':modes,'meal_plans':meals,
            'origin_cities':identities if all(resolved) else set(),'trip_kinds':[fact['trip_kind']],
            'duration_buckets':[dur['bucket']],'stars':[str(stars)] if stars is not None else []}
    search_text=text_key(' '.join([product.title,product.summary or '',*[s['name_fa'] or '' for s in stops],*[h.name for h in hotels]]))
    return fact,values,dates,dict(qualified=int(qualified),checked=timestamp(product.listing_checked_at),
                                valid_until=until,origin_id=origin['id'] if origin else None,
                                route_complete=int(bool(stops) and all(s['resolved'] for s in stops) and product.route_order_known is True),
                                stars=stars,search_text=search_text)


def projection_entries(bundle):
    # Keep each offer row so filters can never combine a date, hotel or price
    # from different choices. Search groups matching rows into family cards.
    return [(offer,*offer_fact(bundle,offer)) for offer in bundle.offers]


def replace_product(db,bundle):
    if bundle.agency.id not in {spec.slug for spec in registry.tours_agencies()}:return
    db.execute('DELETE FROM offer_search WHERE tour_id=?',(bundle.product.id,))
    declared_family_id=bundle.product.extra_attributes.get('card_family_id')
    family_title=bundle.product.extra_attributes.get('card_family_title')
    family_axes=list(bundle.product.extra_attributes.get('card_family_axes') or [])
    for offer,fact,values,dates,extra in projection_entries(bundle):
        # Cross-product grouping is opt-in; fixed tours use their normalized
        # product as the sellable card and expose owned offers as option axes.
        family_id=str(declared_family_id or bundle.product.id)
        fact['family_id']=family_id
        if family_title:fact['family_title']=str(family_title)
        if family_axes:fact['family_axes']=family_axes
        price=fact['price']['per_person_irr']
        departure_sort=min((d['start'] for d in dates if d['kind'] in ('fixed','window') and d['start']),default=None)
        accommodation=fact.get('accommodation') or {}
        db.execute('''INSERT INTO offer_search(result_id,tour_id,family_id,hotel_key,accommodation_key,hotel_name_key,board_key,agency_id,qualified,checked,valid_until,
            origin_id,route_complete,nights,days,bucket,trip_kind,price_irr,price_sort,price_kind,stars,
            availability,search_text,departure_sort,payload_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',(
            offer.id,bundle.product.id,family_id,accommodation.get('hotel_key'),accommodation.get('key'),text_key(accommodation.get('name_fa') or ''),
            '|'.join(fact.get('meal_plans') or []),bundle.agency.id,extra['qualified'],extra['checked'],extra['valid_until'],
            extra['origin_id'],extra['route_complete'],fact['duration']['nights'],fact['duration']['days'],fact['duration']['bucket'],
            fact['trip_kind'],price,float(price) if price is not None else None,fact['price']['kind'],extra['stars'],
            fact['availability']['status'],extra['search_text'],departure_sort,json.dumps(fact,ensure_ascii=False,separators=(',',':'))))
        db.executemany('INSERT INTO offer_search_values VALUES(?,?,?)',((offer.id,facet,str(v)) for facet,vals in values.items() for v in set(vals)))
        db.executemany('INSERT INTO offer_search_dates VALUES(?,?,?,?,?,?)',((offer.id,i,d['kind'],d['start'],d['end'],d['valid_until']) for i,d in enumerate(dates)))
    db.execute("INSERT INTO catalog_meta VALUES('search_revision','1') ON CONFLICT(key) DO UPDATE SET value=CAST(value AS INTEGER)+1")


def rebuild(catalog):
    from travel_crawlers.domain import NormalizedTourBundle
    count=0
    previous=catalog.db.execute("SELECT value FROM catalog_meta WHERE key='search_projection_version'").fetchone()
    incompatible=not previous or previous[0]!=VERSION
    columns={row[1] for row in catalog.db.execute('PRAGMA table_info(offer_search)')}
    if 'family_id' not in columns:
        with catalog.db:
            catalog.db.execute('ALTER TABLE offer_search ADD COLUMN family_id TEXT')
            catalog.db.execute('UPDATE offer_search SET family_id=tour_id WHERE family_id IS NULL')
    if 'departure_sort' not in columns:
        with catalog.db:
            catalog.db.execute('ALTER TABLE offer_search ADD COLUMN departure_sort TEXT')
    for name in ('hotel_key','accommodation_key','hotel_name_key','board_key'):
        if name not in columns:
            with catalog.db:catalog.db.execute(f'ALTER TABLE offer_search ADD COLUMN {name} TEXT')
    with catalog.db:
        catalog.db.execute('CREATE INDEX IF NOT EXISTS offer_search_family ON offer_search(agency_id,family_id)')
        catalog.db.execute('CREATE INDEX IF NOT EXISTS offer_search_family_order ON offer_search(agency_id,family_id,checked DESC,departure_sort)')
        catalog.db.execute('CREATE INDEX IF NOT EXISTS offer_search_family_accommodation ON offer_search(agency_id,family_id,accommodation_key)')
    # One bundle retained at a time; each agency commits independently. A failed
    # agency keeps its previous projection and cannot roll back another agency.
    for agency in (spec.slug for spec in registry.tours_agencies()):
        added=0
        try:
            with catalog.db:
                catalog.db.execute('DELETE FROM offer_search WHERE agency_id=?',(agency,))
                for row in catalog.db.execute('SELECT bundle_json FROM products WHERE agency_id=? ORDER BY id',(agency,)):
                    replace_product(catalog.db,NormalizedTourBundle.model_validate_json(row[0]));added+=1
                catalog.db.execute('INSERT OR REPLACE INTO search_agency_state VALUES(?,?)',(agency,'ready'))
                catalog.db.execute('DELETE FROM catalog_meta WHERE key=?',('search_incompatible_'+agency,))
            count+=added
        except Exception:
            # No source values or parser error text are retained in the warning.
            with catalog.db:
                catalog.db.execute('INSERT OR REPLACE INTO search_agency_state VALUES(?,?)',(agency,'failed'))
                if incompatible:
                    catalog.db.execute('INSERT OR REPLACE INTO catalog_meta VALUES(?,?)',('search_incompatible_'+agency,'1'))
    with catalog.db:
        catalog.db.execute("INSERT INTO catalog_meta VALUES('search_projection_version',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(VERSION,))
        catalog.db.execute("INSERT INTO catalog_meta VALUES('search_revision','1') ON CONFLICT(key) DO UPDATE SET value=CAST(value AS INTEGER)+1")
    return count

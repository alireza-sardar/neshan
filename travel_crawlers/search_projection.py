"""Incremental safe offer search facts. Raw source payloads never enter this table."""
import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from importlib import import_module

import jdatetime
from travel_crawlers.core import places
from travel_crawlers.normalization import text_key
from travel_crawlers import registry

VERSION = 'offer-search-9'
SCHEMA = '''
CREATE TABLE IF NOT EXISTS offer_search(
 result_id TEXT PRIMARY KEY,tour_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
 agency_id TEXT NOT NULL,qualified INTEGER NOT NULL,checked REAL,valid_until REAL,
 origin_id TEXT,route_complete INTEGER,nights INTEGER,days INTEGER,bucket TEXT,trip_kind TEXT,
 price_irr TEXT,price_sort REAL,price_kind TEXT,stars REAL,availability TEXT,search_text TEXT,
 payload_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS offer_search_current ON offer_search(qualified,agency_id,checked,valid_until);
CREATE INDEX IF NOT EXISTS offer_search_tour ON offer_search(tour_id);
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
                meal_plan=meals[0] if len(meals)==1 else None,meal_plans=meals,price=price,
                availability=dict(status=status,checked_at=offer.availability_checked_at or (offer.observed_at if status!='unknown' else None)),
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
    entries=[(offer,*offer_fact(bundle,offer)) for offer in bundle.offers]
    if bundle.product.extra_attributes.get('search_grouping')!='product_options' or not entries:
        return entries
    eligible=[entry for entry in entries if entry[4]['qualified']]
    pool=eligible or entries
    def order(entry):
        price=entry[1]['price'].get('per_person_irr')
        starts=[row.get('start') or '' for row in entry[3]]
        return (price is None,Decimal(price) if price is not None else Decimal(0),min(starts,default=''),entry[0].id)
    representative=min(pool,key=order)
    offer,fact,_,_,base_extra=representative
    values={key:set() for key in ('destinations','transport_modes','meal_plans','origin_cities','trip_kinds','duration_buckets','stars')}
    dates_by_key={};prices=[]
    for _,other_fact,other_values,other_dates,_ in pool:
        for key,items in other_values.items():values.setdefault(key,set()).update(items)
        for row in other_dates:
            dates_by_key.setdefault((row.get('kind'),row.get('start'),row.get('end')),row)
        if other_fact['price'].get('per_person_irr') is not None:prices.append(other_fact['price'])
    dates=sorted(dates_by_key.values(),key=lambda row:(row.get('start') is None,row.get('start') or '',row.get('end') or ''))
    public_dates=[{k:v for k,v in row.items() if k!='valid_until'} for row in dates]
    fact={**fact,'dates':public_dates,'date':public_dates[0] if public_dates else fact['date'],
        'offer_ids':[entry[0].id for entry in pool],'option_count':len(pool),'date_count':len(public_dates)}
    if prices:
        cheapest=min(prices,key=lambda value:Decimal(value['per_person_irr']))
        amounts={value['per_person_irr'] for value in prices}
        fact['price']={**cheapest,'kind':'from' if len(amounts)>1 else cheapest['kind']}
    valid=[entry[4]['valid_until'] for entry in pool if entry[4]['valid_until'] is not None]
    checked=[entry[4]['checked'] for entry in pool if entry[4]['checked'] is not None]
    extra={**base_extra,'qualified':int(bool(eligible)),
        'valid_until':max(valid,default=None),'checked':max(checked,default=None)}
    return [(offer,fact,values,dates,extra)]


def replace_product(db,bundle):
    if bundle.agency.id not in {spec.slug for spec in registry.tours_agencies()}:return
    db.execute('DELETE FROM offer_search WHERE tour_id=?',(bundle.product.id,))
    for offer,fact,values,dates,extra in projection_entries(bundle):
        price=fact['price']['per_person_irr']
        db.execute('INSERT INTO offer_search VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(
            offer.id,bundle.product.id,bundle.agency.id,extra['qualified'],extra['checked'],extra['valid_until'],
            extra['origin_id'],extra['route_complete'],fact['duration']['nights'],fact['duration']['days'],fact['duration']['bucket'],
            fact['trip_kind'],price,float(price) if price is not None else None,fact['price']['kind'],extra['stars'],
            fact['availability']['status'],extra['search_text'],json.dumps(fact,ensure_ascii=False,separators=(',',':'))))
        db.executemany('INSERT INTO offer_search_values VALUES(?,?,?)',((offer.id,facet,str(v)) for facet,vals in values.items() for v in set(vals)))
        db.executemany('INSERT INTO offer_search_dates VALUES(?,?,?,?,?,?)',((offer.id,i,d['kind'],d['start'],d['end'],d['valid_until']) for i,d in enumerate(dates)))
    db.execute("INSERT INTO catalog_meta VALUES('search_revision','1') ON CONFLICT(key) DO UPDATE SET value=CAST(value AS INTEGER)+1")


def rebuild(catalog):
    from travel_crawlers.domain import NormalizedTourBundle
    count=0
    previous=catalog.db.execute("SELECT value FROM catalog_meta WHERE key='search_projection_version'").fetchone()
    incompatible=not previous or previous[0]!=VERSION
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

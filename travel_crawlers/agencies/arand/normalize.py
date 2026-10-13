"""Conservative Arand execution normalization and current-offer decision."""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import jdatetime

from travel_crawlers.catalog import content_hash
from travel_crawlers.domain import (AgencyIdentity, AccommodationOption, DateSpec, DepartureOption,
    Duration, Evidence, Hotel, ItineraryItem, Location, MoneyComponent, NormalizedTourBundle,
    Offer, PriceLine, SourceObservation, StayItem, TourProduct, TransportOption, TransportSegment)

AGENCY = AgencyIdentity(id='arand', slug='arand', name='Arand Tour / آرند تور',
    website_url='https://arandtour.com/', names_by_language={'fa':'آرند تور'})
VERSION = 'arand-normalizer-3'
DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
MONTHS = {x:i for i,x in enumerate('فروردین اردیبهشت خرداد تیر مرداد شهریور مهر آبان آذر دی بهمن اسفند'.split(), 1)}
REVIEW_PATH = Path(__file__).with_name('route_reviews.json')


def plain(value):
    return re.sub(r'\s+', ' ', (value or '').translate(DIGITS).replace('\u200c', ' ')).strip()


def date_spec(value):
    source = plain(value)
    match = re.search(r'(?<!\d)(1[34]\d{2})/(\d{1,2})/(\d{1,2})(?!\d)', source)
    if not match:
        span = re.search(r'(?<!\d)(\d{1,2})\s+تا\s+\d{1,2}\s+('+'|'.join(MONTHS)+r')\s+(1[34]\d{2})(?!\d)', source)
        if span:
            day, mo, year = int(span[1]), MONTHS[span[2]], int(span[3])
            match = span
        else:
            match = re.search(r'(?<!\d)(\d{1,2})\s+('+'|'.join(MONTHS)+r')\s+(1[34]\d{2})(?!\d)', source)
            if not match:
                return None
            day, mo, year = int(match[1]), MONTHS[match[2]], int(match[3])
    else:
        year, mo, day = map(int, match.groups())
    try:
        iso = jdatetime.date(year, mo, day).togregorian().isoformat()
    except ValueError:
        return None
    return DateSpec(original_text=match[0], original_calendar='jalali', original_year=year,
        original_month=mo, original_day=day, iso_date=iso, year_known=True,
        precision='day', conversion_method='jdatetime', value_status='derived')


def fresh(value, now):
    try:
        stamp = datetime.fromisoformat(value)
        return stamp.tzinfo is not None and 0 <= (now-stamp).total_seconds() <= 86400
    except (TypeError, ValueError):
        return False


def review_for(data):
    if not REVIEW_PATH.exists():
        return None
    reviews = json.loads(REVIEW_PATH.read_text())
    digest = hashlib.sha256('\n'.join(x['text'] for x in data['program']).encode()).hexdigest()
    return reviews.get(digest)


def duration_for(glance, primary, program_days=0):
    label = glance.get('مدت') or primary
    source = plain(label)
    both = re.search(r'(\d+)\s*روز\s*و\s*(\d+)\s*شب', source)
    if both:
        days, nights = int(both[1]), int(both[2])
    else:
        match = re.search(r'(\d+(?:\.\d+)?)\s*روزه', source)
        if match and '.' not in match[1]:
            days = int(match[1]); nights = 0 if days == 1 else None
        elif match and match[1] == '0.5':
            # A half-day execution occupies one calendar day and no overnight;
            # retain the fractional published label for detail fidelity.
            days, nights = 1, 0
        else:
            days, nights = None, None
    total = re.search(r'(?<!\d)(\d+)\s*روزه', plain(primary))
    if total and program_days and int(total[1]) == program_days:
        days = program_days
    return Duration(days=days, nights=nights, original_text=label)


def base_money(value, offerid, sid):
    source = plain(value)
    free = source == 'رایگان'
    match = re.fullmatch(r'([\d,]+)\s*(تومان|ریال)', source)
    if not (match or free):
        return None
    amount = '0' if free else str(int(match[1].replace(',', ''))*(10 if match[2] == 'تومان' else 1))
    return MoneyComponent(id=offerid+':base', component_type='package', amount_decimal=amount,
        currency_code='IRR', original_amount_text=value, original_unit='تومان' if free else match[2],
        canonical_unit_factor='10' if not free and match[2] == 'تومان' else '1',
        charge_basis='per_person', mandatory=True, amount_status='known', source_ids=[sid])


def mixed_money(value, primary, offerid, sid):
    source = plain(value)
    unit = r'(?:تومان|ریال|دلار|یورو)'
    piece = rf'\d[\d,]*\s*{unit}'
    if not re.fullmatch(rf'از\s*{piece}(?:\s*\+\s*{piece})+', source):
        return []
    pieces = re.findall(rf'(\d[\d,]*)\s*({unit})', source)
    components = []
    for i, (amount, currency) in enumerate(pieces):
        factor = 10 if currency == 'تومان' else 1
        code = 'IRR' if currency in {'تومان', 'ریال'} else 'USD' if currency == 'دلار' else 'EUR'
        components.append(MoneyComponent(id=f'{offerid}:part:{i}', component_type='quoted_package_part',
            amount_decimal=str(int(amount.replace(',', ''))*factor), currency_code=code,
            original_amount_text=f'{amount} {currency}', original_unit=currency,
            canonical_unit_factor=str(factor), charge_basis='per_person', mandatory=True,
            included_in_displayed_total=False, amount_status='known', source_ids=[sid]))
    visa = re.search(rf'\+\s*(\d[\d,]*)\s*(دلار|یورو)\s*ویزا', plain(primary))
    if visa:
        currency = visa[2]
        components.append(MoneyComponent(id=f'{offerid}:visa', component_type='visa',
            amount_decimal=str(int(visa[1].replace(',', ''))),
            currency_code='USD' if currency == 'دلار' else 'EUR',
            original_amount_text=visa[0].lstrip('+ ').strip(), original_unit=currency,
            canonical_unit_factor='1', charge_basis='per_person', mandatory=True,
            included_in_displayed_total=False, amount_status='known', source_ids=[sid]))
    return components


def normalize(raw, *, now=None):
    now = now or datetime.now(timezone.utc)
    data = raw.payload['detail']; listing = raw.payload.get('listing'); at = raw.observed_at
    if raw.reference.agency_id != 'arand' or data['source_id'] != raw.reference.source_key:
        raise ValueError('arand_normalization_identity_mismatch')
    identity = data['source_id']; key = 'arand:'+identity
    sid = key+':detail:'+content_hash(data)[:16]
    source = SourceObservation(id=sid, agency_id='arand', source_url=raw.reference.source_url,
        observed_at=at, source_type='detail_page', content_hash=content_hash(data), raw_payload=data)
    sources = [source]
    common = dict(agency_id='arand', source_ids=[sid], observed_at=at, extraction_version=VERSION)
    evidence = []
    def ev(entity, field, value, selector, *, status='observed', derivation=None, source_id=sid, checked=at):
        evidence.append(Evidence(id=key+':e:'+str(len(evidence)), entity_id=entity, field_path=field,
            source_id=source_id, selector=selector, raw_value=value, extraction_method='arand_dom_rules',
            value_status=status, derivation=derivation, observed_at=checked))
    glance = {plain(x['label']):x['value'] for x in data['glance']}
    primary = data['top_status']
    movement = glance.get('زمان حرکت') or glance.get('شروع پذیرش') or ''
    start = date_spec(movement)
    first = date_spec(data['program'][0]['date']) if data['program'] else None
    end = date_spec(data['program'][-1]['date']) if data['program'] else None
    listed_date = date_spec(listing.get('date')) if listing else None
    title_date = date_spec(data['page_title'])
    duration = duration_for(glance, primary, len(data['program']))
    review = review_for(data)
    stops = [Location(id=key+f':stop:{i}', name=entry['name']) for i,entry in enumerate(review.get('stops', []))] if review else []
    boarding = glance.get('محل حرکت') or glance.get('محل برگزاری') or ''
    origin = Location(name=boarding, address=boarding, city=review.get('origin_city') if review else None) if boarding else None
    itinerary = [ItineraryItem(sequence=i, day_number=int(plain(x['day'])) if plain(x['day']).isdigit() and int(plain(x['day']))>0 else None,
        date=date_spec(x['date']), description=x['text']) for i,x in enumerate(data['program'])]
    product = TourProduct(id=key, source_tour_id=identity, title=data['title'], canonical_url=raw.reference.source_url,
        source_urls=[raw.reference.source_url], language='fa', summary=data['subtitle'] or primary,
        description='\n'.join(x['text'] for x in data['sections'])[:MAX_DESCRIPTION],
        duration=duration, origin_options=[origin] if origin else [], destination_stops=stops,
        route_order_known=bool(review), return_destination=Location(name=review['return']) if review and review.get('return') else None,
        itinerary=itinerary, tour_type='day_trip' if duration.nights == 0 else 'group_tour',
        currently_offered=False, publication_status='listed' if listing else 'unknown',
        extra_attributes={'qualification':[], 'normalization_status':'reviewed' if review else 'needs_semantic_review',
                          'route_review':review, 'source_sections':data['sections']}, **common)
    ev(key, 'origin_options', boarding, '#glance_tour', status='observed' if boarding else 'unavailable')
    ev(key, 'destination_stops', data['program'], '.itinerary .eachday', status='derived' if review else 'unavailable',
       derivation='reviewed_program_hash' if review else None)
    if review:
        for i, entry in enumerate(review.get('stops', [])):
            ev(key, f'destination_stops[{i}]', entry['name'],
                entry.get('selector', f".itinerary .eachday[{entry['day']-1}] .daily"), status='derived',
                derivation='developer_reviewed_narrative')
    ev(key, 'itinerary', data['program'], '.itinerary .eachday')
    stamp = None
    if start:
        match = re.search(r'(?:ساعت\s*)?(\d{1,2}:\d{2})', plain(movement))
        if match:
            try: stamp = datetime.fromisoformat(start.iso_date+'T'+match[1]).replace(tzinfo=ZoneInfo('Asia/Tehran')).isoformat()
            except ValueError: pass
    status = 'sold_out' if re.search(r'تکمیل ظرفیت|ظرفیت تکمیل|لغو', plain(primary)) else 'limited' if 'محدود' in primary else 'available' if 'موجود' in primary else 'unknown'
    local_today = now.astimezone(ZoneInfo('Asia/Tehran')).date().isoformat()
    if start and start.iso_date < local_today: status = 'expired'
    depid = key+':departure'
    departure = DepartureOption(id=depid, tour_id=key, source_departure_id=identity,
        schedule_type='fixed' if start else 'unknown', start=start, end=end, start_datetime=stamp,
        timezone='Asia/Tehran' if stamp else None, duration=duration, availability_status=status, **common)
    ev(depid, 'start', movement, '#glance_tour', status='derived' if start else 'unavailable', derivation='explicit Jalali year and Asia/Tehran clock')
    mode_text = glance.get('وسیله نقلیه اصلی') or ''
    mode = 'bus' if any(s in plain(mode_text) for s in ('اتوبوس','مینی بوس','میدل باس')) else 'train' if 'قطار' in mode_text else 'flight' if any(s in mode_text for s in ('هواپیما','پرواز')) else 'walking' if 'پیاده' in mode_text else 'unknown'
    no_transport = bool(review and review.get('onsite') and not mode_text)
    transport=[]; transport_id=None
    if mode_text:
        transport_id = key+':transport'
        transport = [TransportOption(id=transport_id, tour_id=key, included_in_package=True,
            segments=[TransportSegment(id=transport_id+':0', sequence=0, mode=mode, origin=origin,
                departure_datetime=stamp, vehicle_type=mode_text, original_text=mode_text)], **common)]
        ev(transport_id, 'segments', mode_text, '#glance_tour')
    hotels=[]; accommodation=[]; accommodation_id=None
    if review:
        stays=[]
        for i, stay in enumerate(review.get('stays', [])):
            hid=key+f':stay:{i}'
            hotels.append(Hotel(id=hid, name=stay['name'], property_type=stay.get('type','other'),
                star_rating=stay.get('stars'), star_rating_source='source_stay_category' if stay.get('stars') is not None else None,
                location=Location(name=stay.get('city')) if stay.get('city') else None, **common))
            stays.append(StayItem(hotel_id=hid, nights=stay.get('nights')))
            ev(hid, 'name', stay, stay.get('selector','#glance_tour'), status='derived', derivation='reviewed_program_hash')
        if stays:
            accommodation_id=key+':accommodation'
            accommodation=[AccommodationOption(id=accommodation_id, tour_id=key, selection_mode='category', stay_items=stays, **common)]
    offerid=key+':offer'
    price_text=glance.get('قیمت') or data['booking'].get('per_person') or ''
    person_text=data['booking'].get('per_person') or price_text
    foreign = bool(listing and 1 in listing.get('categories', []))
    money=base_money(person_text, offerid, sid)
    components=mixed_money(person_text, primary, offerid, sid) if foreign else []
    fare_known=bool(money and not plain(price_text).startswith('از ') and '+' not in price_text and
        plain(price_text) in {plain(person_text),''})
    fare_qualified = fare_known or bool(components and plain(price_text)==plain(person_text))
    package_parts=[component for component in components if component.component_type=='quoted_package_part']
    extra_parts=[component for component in components if component.component_type!='quoted_package_part']
    lines=[PriceLine(id=offerid+':line', offer_id=offerid, original_label='قیمت هر نفر',
        traveler_category='unspecified', charge_basis='per_person',
        components=package_parts or [money], source_ids=[sid])] if components or money else []
    offer=Offer(id=offerid, tour_id=key, source_offer_id=identity, origin=origin, departure_scope='specified',
        departure_ids=[depid], accommodation_option_id=accommodation_id, transport_option_id=transport_id,
        price_kind='exact' if fare_known else 'from' if components else 'indicative' if price_text else 'unknown',
        price_completeness='complete' if fare_known else 'partial' if price_text else 'unknown',
        price_lines=lines, price_components=extra_parts, advertised_price_text=price_text or None, availability_status=status,
        availability_checked_at=at, price_observed_at=at,
        booking_url=raw.reference.source_url if data['booking']['enabled'] else None,
        booking_method='source_registration' if data['booking']['enabled'] else None,
        extra_attributes={'booking_evidence':data['booking']}, **common)
    ev(offerid, 'price_lines', {'price':price_text,'person':person_text,'top_status':primary}, '#glance_tour,#information_form #cspan_show',
       status='derived' if components or money else 'unavailable')
    reasons=[];checked=raw.payload.get('listing_at')
    if listing and checked and listing.get('id')==identity:
        lsid=key+':listing:'+content_hash(listing)[:16]
        sources.append(SourceObservation(id=lsid, agency_id='arand', source_url=listing['listing_urls'][0],
            observed_at=checked, source_type='category_card', content_hash=content_hash(listing), raw_payload=listing))
        product.listing_checked_at=checked;product.current_listing_urls=listing['listing_urls'];product.listing_visibility='visible'
        ev(key, 'currently_offered', listing, '#moreInfo .trippack', source_id=lsid, checked=checked)
    else:reasons.append('no_matching_primary_listing')
    if not fresh(at,now) or not fresh(checked,now):reasons.append('stale_or_unverified_capture')
    if not start or start.iso_date < local_today or (stamp and datetime.fromisoformat(stamp) <= now.astimezone(ZoneInfo('Asia/Tehran'))) or (start and start.iso_date==local_today and not stamp):
        reasons.append('no_future_departure')
    if any(x and start and x.iso_date != start.iso_date for x in (first,listed_date,title_date)):
        reasons.append('conflicting_departure_date')
    if not data['booking']['enabled']:reasons.append('no_enabled_purchase_or_reservation')
    if status not in {'available','limited'}:reasons.append('nonpositive_capacity')
    if not origin:reasons.append('unknown_exact_origin')
    if not review and data['program'] and any(x['text'] for x in data['program']) and not data['title'].startswith('ایونت '):
        reasons.append('needs_semantic_review')
    if data['title'].startswith('ایونت '):reasons.append('unsupported_event_template')
    if not data['program'] or not any(x['text'] for x in data['program']):reasons.append('missing_route_program')
    if mode=='unknown' and not no_transport:reasons.append('unknown_included_mode')
    if duration.nights and not accommodation:reasons.append('unqualified_accommodation')
    if accommodation and duration.nights is not None and sum(x.nights or 0 for x in accommodation[0].stay_items) != duration.nights:
        reasons.append('accommodation_night_conflict')
    if not fare_qualified:reasons.append('incomplete_or_unqualified_price')
    if listing and not set(listing.get('categories',[])) & {1,2,3}:reasons.append('unsupported_listing_template')
    product.currently_offered=not reasons
    product.extra_attributes['qualification']=reasons
    offer.extra_attributes['qualification']=reasons
    return NormalizedTourBundle(agency=AGENCY, product=product, departures=[departure], hotels=hotels,
        accommodation_options=accommodation, transport_options=transport, offers=[offer], sources=sources, evidence=evidence)


MAX_DESCRIPTION=32000

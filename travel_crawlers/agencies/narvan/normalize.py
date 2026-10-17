"""Conservative Narvan normalization; unknown fare basis never becomes per-person."""
import json
import re
from datetime import datetime,timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import jdatetime

from travel_crawlers.catalog import content_hash
from travel_crawlers.domain import (AgencyIdentity,AccommodationOption,DateSpec,DepartureOption,
    Duration,Evidence,Hotel,ItineraryItem,Location,MoneyComponent,NormalizedTourBundle,Offer,
    PriceLine,SourceObservation,StayItem,TourProduct,TransportOption,TransportSegment)

AGENCY=AgencyIdentity(id='narvan',slug='narvan',name='Narvan Ecotour / نارون اکوتور',
    website_url='https://narvanecotour.com/',names_by_language={'fa':'نارون اکوتور'})
VERSION='narvan-normalizer-6'
DIGITS=str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','01234567890123456789')
MONTHS={name:i for i,name in enumerate('فروردین اردیبهشت خرداد تیر مرداد شهریور مهر آبان آذر دی بهمن اسفند'.split(),1)}
MONTH_RE='|'.join(MONTHS)
REVIEWS=json.loads(Path(__file__).with_name('route_reviews.json').read_text())


def plain(value):
    return re.sub(r'\s+',' ',(value or '').translate(DIGITS).replace('\u200c',' ')).strip()


def _date(year,month,day,label):
    try:iso=jdatetime.date(year,month,day).togregorian().isoformat()
    except ValueError:return None
    return DateSpec(original_text=label,original_calendar='jalali',original_year=year,
        original_month=month,original_day=day,iso_date=iso,year_known=True,
        precision='day',conversion_method='jdatetime',value_status='derived')


def listing_dates(value):
    source=plain(value)
    both=re.search(rf'(?<!\d)(\d{{1,2}})\s+({MONTH_RE})\s+تا\s+(\d{{1,2}})\s+({MONTH_RE})\s+(1[34]\d{{2}})',source)
    if both:
        first=_date(int(both[5]),MONTHS[both[2]],int(both[1]),both[0])
        last=_date(int(both[5]),MONTHS[both[4]],int(both[3]),both[0])
        return first,last
    same=re.search(rf'(?<!\d)(\d{{1,2}})\s+تا\s+(\d{{1,2}})\s+({MONTH_RE})\s+(1[34]\d{{2}})',source)
    if same:
        return (_date(int(same[4]),MONTHS[same[3]],int(same[1]),same[0]),
            _date(int(same[4]),MONTHS[same[3]],int(same[2]),same[0]))
    one=re.search(rf'(?<!\d)(\d{{1,2}})\s+({MONTH_RE})\s+(1[34]\d{{2}})',source)
    if one:
        date=_date(int(one[3]),MONTHS[one[2]],int(one[1]),one[0])
        return date,date
    return None,None


def calendar_dates(calendars):
    """Translate the owning widget's month labels, not its numeric keys."""
    ranges=[];key_mismatches=0
    for calendar in calendars or []:
        if calendar.get('events'):
            labels=calendar.get('month_labels') or {}
            for event in calendar['events']:
                values=[];relabelled=False
                for key in ('start','end'):
                    raw=plain(event.get(key))
                    hit=re.fullmatch(r'(1[34]\d{2})-(\d{2})-(\d{2})',raw)
                    if not hit:return None,None,'invalid_event_date',key_mismatches
                    mapped=plain(labels.get(str(int(hit[2]))))
                    if mapped not in MONTHS:return None,None,'unmapped_event_month',key_mismatches
                    value=_date(int(hit[1]),MONTHS[mapped],int(hit[3]),f'{int(hit[3])} {mapped} {hit[1]}')
                    if not value:return None,None,'invalid_event_date',key_mismatches
                    values.append(value)
                    relabelled |= int(hit[2])!=MONTHS[mapped]
                if values[1].iso_date<values[0].iso_date:
                    return None,None,'reversed_event_range',key_mismatches
                ranges.append(tuple(values))
                key_mismatches+=int(relabelled)
            continue
        label=plain(calendar.get('month'))
        month=re.fullmatch(rf'({MONTH_RE})\s+(1[34]\d{{2}})',label)
        if not month:return None,None,'invalid_visible_month',key_mismatches
        year,month_number=int(month[2]),MONTHS[month[1]]
        for cell in calendar.get('days') or []:
            day_text=plain(cell.get('day'))
            if not re.fullmatch(r'\d{1,2}',day_text):
                return None,None,'invalid_visible_day',key_mismatches
            day=int(day_text)
            value=_date(year,month_number,day,f'{day} {month[1]} {year}')
            if not value:return None,None,'invalid_visible_day',key_mismatches
            key=f'{year:04d}-{month_number:02d}-{day:02d}'
            if cell.get('css_key') and cell['css_key']!=key:key_mismatches+=1
            ranges.append((value,value))
    if not ranges:return None,None,'absent',key_mismatches
    ordered=sorted(ranges,key=lambda pair:pair[0].iso_date)
    for previous,current in zip(ordered,ordered[1:]):
        gap=(datetime.fromisoformat(current[0].iso_date)-datetime.fromisoformat(previous[1].iso_date)).days
        if gap<0:return None,None,'overlapping_event_ranges',key_mismatches
        if gap>1:return None,None,'noncontiguous_visible_days',key_mismatches
    if (datetime.fromisoformat(ordered[-1][1].iso_date)-datetime.fromisoformat(ordered[0][0].iso_date)).days>44:
        return None,None,'calendar_range_limit',key_mismatches
    return ordered[0][0],ordered[-1][1],'valid',key_mismatches


def fresh(value,now):
    try:
        stamp=datetime.fromisoformat(value)
        return stamp.tzinfo is not None and 0<=(now-stamp).total_seconds()<=86400
    except (TypeError,ValueError):return False


def reviewed_route(url,program):
    slug=url.rstrip('/').split('/')[-1]
    review=REVIEWS.get(slug)
    if not review:return [],None
    stops=[]
    for item in review['stops']:
        day=item['day']-1
        if day<len(program) and plain(item['evidence']) in plain(program[day]['text']):
            stops.append(item)
    return stops,None


# Names below were reviewed against Narvan's authored day programs, not titles or
# transit diagrams. A name is emitted only from an owned movement/visit clause.
ROUTE_NAMES=tuple(sorted(set('''سائوپائولو|مانائوس|رودخانه آمازون|ایگواسو|فوز دو ایگواسو|ریودوژانیرو|
ساحل کوپاکابانا|مجسمه مسیح منجی|آدیس آبابا|آدیس‌آبابا|آربا مینچ|دریاچه چامو|کنسو|
Konso|Turmi|تورمی|اوموراته|جینکا|پارک ملی ماگو|موزه ملی اتیوپی|توکیو|آساکوسا|
معبد سنسوجی|هاکونه|اوواکودانی|تاکایاما|شیراکاواگو|کیوتو|نارا|اوساکا|دهلی|
تاج محل|سونمارگ|سرینگر|دریاچه دال|پاهالگام|نایروبی|نایواشا|ماسایی مارا|بیشکک|
سونگ کول|سونگ‌کول|آلتین آرشان|آلتین‌آرشان|آلماتی|کولسای|کایندی|دره چارین|
مسکو|مورمانسک|تریبرکا|دهکده سامی‌ها|کشتی یخ‌شکن لنین|پاریس|برج ایفل|
لیسه فیورد|Preikestolen|ریکیاویک|پارک ملی تینگولیر|Gullfoss|Seljalandsfoss|
Skógafoss|Reynisfjara|Jökulsárlón|Diamond Beach|Blue Lagoon|میلان|میدان دومو|
لیما|ایکا|پاراکاس|هواکاچینا|کوزکو|دره مقدس|ماراس|اولانتای تامبو|آگوآس کالینته|
ماچوپیچو'''.replace('\n','').split('|')),key=len,reverse=True))
ROUTE_ACTION=re.compile(r'(?:به\s*سمت|به\s*سوی|به\s*مقصد|راهی|وارد|ورود\s*به|می\s*رسیم|بازدید\s*از|دیدن\s*از|گشت\s*(?:در|شهری)|در\s+|به\s+)')
ROUTE_CANONICAL={'Konso':'کنسو','Turmi':'تورمی'}


def narrative_route(program,annotated=(),reviewed_names=()):
    """Keep ordered authored visits; skip optional excursions and airside transit."""
    results=list(annotated);seen={(x['day'],plain(x['name'])) for x in results}
    vocabulary=tuple(dict.fromkeys((*ROUTE_NAMES,*reviewed_names)))
    for index,day in enumerate(program,1):
        for fragment in re.split(r'[.؛\n]+',day['text']):
            claim=plain(fragment)
            if not claim or any(x in claim for x in ('اختیاری','در صورت تمایل','در صورت علاقه')):
                continue
            if 'توقف' in claim and 'فرودگاه' in claim and not any(x in claim for x in ('گشت','هتل','بازدید')):
                continue
            spans=[]
            for name in vocabulary:
                term=plain(name)
                match=re.search(r'(?<![\w])'+re.escape(term)+r'(?![\w])',claim)
                canonical=ROUTE_CANONICAL.get(name,name)
                if not match or (index,plain(canonical)) in seen or any(
                        match.start()<end and match.end()>start for start,end in spans):continue
                whole_day=plain(day['text'])
                activity=bool(re.search(r'\b(?:گشت|هتل|بازدید|اقامت)\b',whole_day))
                if (re.search(r'فرودگاه\s+'+re.escape(term)+r'\b',whole_day)
                        and 'برای پرواز' in whole_day and not activity):
                    continue
                if (re.search(r'برای\s+پرواز\s+به\s+'+re.escape(term)+r'\b',claim)
                        and not re.search(r'به\s+'+re.escape(term)+r'\s+می\s*رسیم',whole_day)):
                    continue
                if ('پرواز' in claim and any(x in whole_day for x in ('برای بازگشت','برای برگشت'))
                        and 'برای پرواز' in whole_day and not activity):
                    continue
                before=claim[max(0,match.start()-32):match.start()]
                after=claim[match.end():match.end()+30]
                if not (ROUTE_ACTION.search(before) or re.search(r'(?:می\s*رسیم|گشت|بازدید|اقامت|شب\s*را)',after)):
                    continue
                if re.search(r'(?:از|فرودگاه)\s*$',before) and 'پرواز' in claim and not any(
                        x in claim for x in ('هتل','گشت','بازدید','اقامت')):
                    continue
                results.append({'day':index,'name':canonical,'evidence':fragment.strip()[:500],
                    'selector':day.get('selector') or f'.jet-listing-grid__item[{index-1}]'})
                seen.add((index,plain(canonical)));spans.append(match.span())
    # The source position within a shared sentence matters too: the alias
    # vocabulary is longest-first for matching, not an itinerary ordering.
    def source_position(item):
        body=plain(program[item['day']-1]['text'])
        evidence=plain(item['evidence'])
        phrase_at=body.find(evidence)
        name_at=evidence.find(plain(item['name']))
        return (item['day'],(phrase_at if phrase_at>=0 else len(body))+
            (name_at if name_at>=0 else 0))
    return sorted(results,key=source_position)


def narrative_origin(data):
    top=data.get('top') or []
    first=(data.get('program') or [{}])[0]
    day=plain(first.get('text'))
    outward=next((x for x in top if re.search(r'\bاز\s+',plain(x))),None)
    address=None
    if outward:
        match=re.search(r'\bاز\s+([^،.]+)',plain(outward))
        if match:address=re.split(r'\s+(?:خواهیم|حرکت|ساعت)\b',match[1])[0].strip()
    patterns=(
        (r'از\s+(فرودگاه امام(?: خمینی)?(?: تهران)?)\b','تهران'),
        (r'از\s+(تهران)\b','تهران'),
        (r'\b(تهران)\s+را\s+(?:به\s+مقصد|ترک)','تهران'),
        (r'\b(سفر(?:مان| ما)?\s+از\s+پاریس)\b','پاریس'),
    )
    for pattern,city in patterns:
        hit=re.search(pattern,day)
        if hit:return address,city,first.get('text'),first.get('selector')
    return address,None,outward,'.elementor-image-box-content' if outward else None


def _duration(facts,program,services=()):
    label=next((x for x in facts if 'روزه' in plain(x) or 'روز و' in plain(x)),None)
    days=len(program) if len(program)>1 and all(re.search(r'روز\s+(?:اول|دوم|سوم|چهارم|پنجم|ششم|هفتم|هشتم|نهم|دهم)',plain(x['heading'])) for x in program) else None
    if days is None and (label and ('نیم روزه' in plain(label) or 'یک روزه' in plain(label))):days=1
    stay=next((x for x in facts if re.search(r'\bشب\b',plain(x))),None)
    if not stay:
        stay=next((value for group in services for value in group.get('values',[])
            if re.search(r'(?:اقامت|هتل|کمپ|خانه).{0,30}|.{0,30}(?:اقامت|هتل|کمپ|خانه)',plain(value))
            and re.search(r'(?:\d+|یک|دو|سه|چهار)\s*شب',plain(value))),None)
    nights=None
    if stay:
        match=re.search(r'(\d+|یک|دو|سه|چهار)\s*شب',plain(stay))
        if match:nights=int(match[1]) if match[1].isdigit() else {'یک':1,'دو':2,'سه':3,'چهار':4}[match[1]]
    if days==1 and stay is None:nights=0
    return Duration(days=days,nights=nights,original_text=label or stay),stay


def _foreign_money(facts,offerid,sid):
    """Keep the authored USD room rates apart from estimated airfare/visa."""
    lines=[];extras=[];advertised=None
    for text_value in facts:
        source=plain(text_value)
        room=re.search(r'^هزینه تور\s*(\(سینگل\))?\s*([\d,]+)\s*دلار\b',source)
        if room:
            ordinal=len(lines)
            comp=MoneyComponent(id=f'{offerid}:room:{ordinal}',component_type='package_base',
                amount_decimal=str(int(room[2].replace(',',''))),currency_code='USD',
                original_amount_text=text_value,original_unit='دلار',canonical_unit_factor='1',
                charge_basis='unknown',mandatory=True,included_in_displayed_total=False,
                amount_status='known',conditions=source[room.end():].strip() or None,source_ids=[sid])
            lines.append(PriceLine(id=f'{offerid}:line:{ordinal}',offer_id=offerid,
                traveler_category='unspecified',room_occupancy=1 if room[1] else None,
                charge_basis='unknown',components=[comp],original_label='هزینه تور (سینگل)' if room[1] else 'هزینه تور',
                source_ids=[sid]))
            if not room[1]:advertised=text_value
            continue
        flight=re.search(r'(?<!\d)([\d,]+)\s*میلیون\s*تومان',source)
        if flight and ('پرواز' in source or 'ایرلاین' in source):
            extras.append(MoneyComponent(id=offerid+':airfare',component_type='flight',
                amount_decimal=str(int(flight[1].replace(',',''))*10_000_000),currency_code='IRR',
                original_amount_text=text_value,original_unit='میلیون تومان',canonical_unit_factor='10000000',
                charge_basis='unknown',mandatory=True,included_in_displayed_total=False,
                amount_status='known',conditions='برآورد؛ نیازمند استعلام قیمت در لحظه خرید' if 'استعلام' in source else 'برآورد',
                source_ids=[sid]))
            domestic_flight=re.search(r'بلیت داخلی\s*:?\s*([\d,]+)\s*دلار',source)
            if domestic_flight:
                extras.append(MoneyComponent(id=offerid+':domestic_airfare',component_type='flight',
                    amount_decimal=str(int(domestic_flight[1].replace(',',''))),currency_code='USD',
                    original_amount_text=domestic_flight[0],original_unit='دلار',canonical_unit_factor='1',
                    charge_basis='unknown',mandatory=True,included_in_displayed_total=False,
                    amount_status='known',conditions='بلیت داخلی؛ استعلام در لحظه خرید' if 'استعلام' in source else 'بلیت داخلی',
                    source_ids=[sid]))
            continue
        visa=re.search(r'^هزینه ویزا.{0,90}?([\d,]+)\s*دلار',source)
        if visa:
            extras.append(MoneyComponent(id=offerid+':visa',component_type='visa',
                amount_decimal=str(int(visa[1].replace(',',''))),currency_code='USD',
                original_amount_text=text_value,original_unit='دلار',canonical_unit_factor='1',
                charge_basis='unknown',mandatory=True,included_in_displayed_total=False,
                amount_status='known',source_ids=[sid]))
    return lines,extras,advertised


def _named_stay(services):
    for group in services:
        values=group.get('values') or []
        if len(values)<2 or 'هتل' not in plain(values[0]):continue
        source=plain(values[1])
        match=re.search(r'(\d+|یک|دو|سه|چهار)\s*شب\s*هتل\s+([^()،.]+)',source)
        if not match:continue
        name=match[2].strip()
        if re.match(r'^(?:\d+|یک|دو|سه|چهار|پنج)\s*ستاره',name):continue
        nights=int(match[1]) if match[1].isdigit() else {'یک':1,'دو':2,'سه':3,'چهار':4}[match[1]]
        return 'هتل '+name,nights,group
    return None


def normalize(raw,*,now=None):
    now=now or datetime.now(timezone.utc)
    data=raw.payload['detail'];listing=raw.payload.get('listing');checked=raw.payload.get('listing_at')
    if data['url']!=raw.reference.source_url or raw.reference.agency_id!='narvan':
        raise ValueError('narvan_normalization_identity_mismatch')
    identity=raw.reference.source_key
    if listing and listing['family']!=data['family']:
        raise ValueError('narvan_listing_family_mismatch')
    if listing and data['family']=='domestic' and identity!=('post-'+str(data['source_id'])):
        raise ValueError('narvan_product_identity_mismatch')
    key='narvan:'+identity
    sid=key+':detail:'+content_hash(data)[:16]
    sources=[SourceObservation(id=sid,agency_id='narvan',source_url=data['url'],observed_at=raw.observed_at,
        source_type='detail_page',content_hash=content_hash(data),raw_payload=data)]
    common=dict(agency_id='narvan',source_ids=[sid],observed_at=raw.observed_at,extraction_version=VERSION)
    evidence=[]
    def ev(entity,field,value,selector,status='observed',source_id=sid,at=raw.observed_at):
        evidence.append(Evidence(id=key+':e:'+str(len(evidence)),entity_id=entity,field_path=field,
            source_id=source_id,selector=selector,raw_value=value,extraction_method='narvan_dom_rules',
            value_status=status,observed_at=at))
    start,end=listing_dates(listing.get('date_text')) if listing and not listing.get('date_conflict') else (None,None)
    top=data['top']
    if not start:
        for claim in top:
            start,end=listing_dates(claim)
            if start:break
    calendar_start,calendar_end,calendar_status,calendar_key_mismatches=calendar_dates(data.get('calendar'))
    calendar_conflict=bool(start and calendar_start and
        (start.iso_date!=calendar_start.iso_date or (end.iso_date if end else None)!=calendar_end.iso_date))
    if not start and listing and calendar_status=='valid':
        start,end=calendar_start,calendar_end
    origin_text,origin_city,origin_claim,origin_selector=narrative_origin(data)
    stated_top_cities={hit[1] for value in top if (hit:=re.search(
        r'\bاز\s+(تهران|شیراز|اصفهان|تبریز|مشهد|کرج)\b',plain(value)))}
    origin_conflict=bool(origin_city and stated_top_cities and stated_top_cities!={origin_city})
    if origin_conflict:origin_city=None;origin_text=None
    review=REVIEWS.get(data['url'].rstrip('/').split('/')[-1])
    reviewed,route_issue=reviewed_route(data['url'],data['program'])
    route=narrative_route(data['program'],reviewed,
        (item['name'] for item in review.get('stops',[])) if review else ())
    if review and review.get('origin_city') and review.get('origin_map_place') in data.get('map_places',[]):
        if data['program'] and review.get('origin_evidence') in data['program'][0]['text']:
            origin_city=review['origin_city'];origin_claim=review['origin_evidence']
    origin=Location(name=origin_text or origin_city,address=origin_text,city=origin_city) if origin_text or origin_city else None
    stops=[Location(id=key+f':stop:{i}',name=item['name']) for i,item in enumerate(route or [])]
    duration,stay=_duration(data['facts'],data['program'],data['services'])
    itinerary=[ItineraryItem(sequence=i,day_number=i+1 if plain(day['heading']).startswith('روز ') else None,
        title=day['heading'],description=day['text']) for i,day in enumerate(data['program'])]
    product=TourProduct(id=key,source_tour_id=data['source_id'] or identity,title=data['title'],
        canonical_url=data['url'],source_urls=[data['url']],language='fa',summary=data['page_title'],
        origin_options=[origin] if origin else [],destination_stops=stops,route_order_known=bool(route),
        return_destination=Location(name=review['return_city'],city=review['return_city'])
            if review and review.get('return_city') and data['program'] and
                review.get('return_evidence') in data['program'][-1]['text'] else
            Location(name=origin_city,city=origin_city) if origin_city and any('تهران' in plain(x) for x in top[1:]) else None,
        duration=duration,itinerary=itinerary,tour_type='day_trip' if duration.nights==0 else 'group_tour',
        images=[{'url':data['image_url']}] if data.get('image_url') else [],
        currently_offered=False,publication_status='listed' if listing else 'unknown',
        listing_visibility='visible' if listing else 'unlisted',
        listing_checked_at=checked,current_listing_urls=list(dict.fromkeys(
            m['listing_url'] for m in listing.get('memberships',[]))) if listing and listing.get('memberships')
            else [raw.payload['listing_url']] if listing else [],
        extra_attributes={'qualification':[],'route_review_status':route_issue or
            ('reviewed' if reviewed else 'derived' if route else 'unresolved'),'stay_category':stay,
            'source_top':top,'source_facts':data['facts'],'source_services':data['services'],
            'calendar_status':calendar_status,'calendar_key_mismatches':calendar_key_mismatches,
            'calendar_date_conflict':calendar_conflict,'map_places':data.get('map_places',[]),
            'origin_conflict':origin_conflict,
            'inquiry_action':data.get('inquiry_action'),
            'registration':data.get('registration')},**common)
    ev(key,'itinerary',data['program'],'.jet-listing-grid__item')
    ev(key,'origin_options',origin_claim,
        origin_selector or '.elementor-image-box-content,.jet-listing-grid__item',
        'derived' if origin else 'unavailable')
    if data.get('calendar'):
        ev(key,'extra_attributes.calendar_status',data['calendar'],'.ee-calendar',
            'conflicting' if calendar_conflict else 'observed')
    if data.get('map_places'):
        ev(key,'extra_attributes.map_places',data['map_places'],'svg.e-fas-map-marked-alt')
    if data.get('inquiry_action'):
        ev(key,'extra_attributes.inquiry_action',data['inquiry_action'],'a.elementor-button')
    if data.get('registration'):
        ev(key,'extra_attributes.registration',data['registration'],'a.elementor-button,footer a[href]')
    for i,item in enumerate(route or []):
        ev(key,f'destination_stops[{i}]',item['evidence'],item.get('selector') or
            data['program'][item['day']-1]['selector'],'derived')
    if listing:
        for member in listing.get('memberships') or [dict(listing_url=raw.payload['listing_url'],selector=listing['selector'],
            date_text=listing.get('date_text'),stock=listing['stock'],sold_out=listing['sold_out'])]:
            lsid=key+':listing:'+content_hash(member)[:16]
            sources.append(SourceObservation(id=lsid,agency_id='narvan',source_url=member['listing_url'],
                observed_at=checked,source_type='category_card',content_hash=content_hash(member),raw_payload=member))
            ev(key,'currently_offered',member,member['selector'],source_id=lsid,at=checked)
    depid=key+':departure'
    registration=data.get('registration') or {}
    channel_verified=registration.get('kind')=='telegram' and registration.get('channel_match') is True
    cart_verified=bool(data.get('cart_enabled') and registration.get('kind') in
        (None,'absent','source_cart'))
    booking_method='source_cart' if cart_verified else 'agency_registration_channel' if channel_verified else None
    departure=DepartureOption(id=depid,tour_id=key,source_departure_id=data['source_id'] or identity,
        schedule_type='fixed' if start else 'unknown',start=start,end=end,
        duration=duration,availability_status='sold_out' if data['stock']=='outofstock' or listing and listing['sold_out'] else
            'on_request' if booking_method else 'unknown',**common)
    ev(depid,'start',listing.get('date_text') if listing else None,listing['selector'] if listing else 'none',
        'derived' if start else 'unavailable')
    transport=[];transport_id=None
    vehicle=next((x for x in data['facts'] if any(s in plain(x) for s in ('اتوبوس','مینی بوس','میدل باس','قطار','پرواز','هواپیما','نقلیه شخصی'))),None)
    if not vehicle and review and review.get('transport_evidence') and data['program']:
        if review['transport_evidence'] in data['program'][0]['text']:
            vehicle=review['transport_evidence']
    if vehicle:
        mode='bus' if any(s in plain(vehicle) for s in ('اتوبوس','مینی بوس','میدل باس')) else 'train' if 'قطار' in vehicle else 'flight' if any(s in vehicle for s in ('پرواز','هواپیما')) else 'car' if 'شخصی' in vehicle else 'other' if 'دوچرخه' in vehicle else 'unknown'
        transport_id=key+':transport'
        transport=[TransportOption(id=transport_id,tour_id=key,segments=[TransportSegment(
            id=transport_id+':0',sequence=0,mode=mode,vehicle_type=vehicle,original_text=vehicle)],
            included_in_package=None,**common)]
        ev(transport_id,'segments',vehicle,'.elementor-icon-box-content')
    hotels=[];accommodation=[];accommodation_id=None
    expected_hotels=review.get('hotels',[]) if review else []
    reviewed_hotels=[item for item in expected_hotels if item['heading'] in data.get('hotel_headings',[])]
    stay_plan=review.get('stays',[]) if review else []
    reviewed_stays=bool(stay_plan and len(reviewed_hotels)==len(expected_hotels) and
        all(item['hotel'] in {hotel['name'] for hotel in reviewed_hotels} and
            all(1<=day<=len(data['program']) and item['evidence'] in data['program'][day-1]['text']
                for day in item['days']) for item in stay_plan))
    product.extra_attributes['stay_review_status']=(
        'reviewed' if reviewed_stays else 'source_changed' if expected_hotels else 'not_applicable')
    if reviewed_stays:
        accommodation_id=key+':accommodation'
        ids={};items=[]
        for i,item in enumerate(reviewed_hotels):
            hid=key+f':hotel:{i}'
            ids[item['name']]=hid
            hotels.append(Hotel(id=hid,name=item['name'],location=Location(name=item['city'],city=item['city']),
                property_type=item['kind'],star_rating=5,star_rating_source=item['heading'],**common))
            ev(hid,'name',item['heading'],'h2,h3,h4,h5')
        for item in stay_plan:
            items.append(StayItem(hotel_id=ids[item['hotel']],nights=None))
        accommodation=[AccommodationOption(id=accommodation_id,tour_id=key,selection_mode='fixed',
            stay_items=items,extra_attributes={'nights_unassigned':True,
                'stay_day_groups':[item['days'] for item in stay_plan]},**common)]
        ev(accommodation_id,'stay_items',stay_plan,'.jet-listing-grid__item','derived')
    elif stay:
        accommodation_id=key+':accommodation'
        named=_named_stay(data['services'])
        if named:
            hotel_name,hotel_nights,group=named
            hid=key+':hotel:0'
            hotels=[Hotel(id=hid,name=hotel_name,property_type='hotel',**common)]
            accommodation=[AccommodationOption(id=accommodation_id,tour_id=key,selection_mode='fixed',
                stay_items=[StayItem(hotel_id=hid,nights=hotel_nights)],
                extra_attributes={'source_category':stay},**common)]
            ev(hid,'name',group,group['selector'])
        else:
            accommodation=[AccommodationOption(id=accommodation_id,tour_id=key,selection_mode='category',
                extra_attributes={'source_category':stay,'nights':duration.nights,'hotel_identity':'unknown'},**common)]
        ev(accommodation_id,'extra_attributes.source_category',stay,'.elementor-icon-box-content')
    offerid=key+':offer'
    meta=data['product_meta'];amount=meta.get('product:price:amount');currency=meta.get('product:price:currency')
    display=next((x for x in data['facts'] if 'تومان' in x or 'ریال' in x),None)
    display_amount=re.search(r'([\d,]+)\s*(تومان|ریال)',plain(display)) if display else None
    capacity=data.get('person_capacity') or []
    person_quantity=bool(re.search(r'تعداد\s*نفرات',plain(data.get('quantity_label'))))
    cart_person=bool(cart_verified and capacity and (person_quantity or
        'virtual' in data.get('product_tags',[]) and 'product-type-simple' in data.get('product_tags',[])))
    price_basis='per_person' if (display and re.search(r'(?:هر\s*نفر|به\s*ازای\s*هر\s*نفر)',plain(display))
        or person_quantity or cart_person) else 'unknown'
    coherent=bool(amount and re.fullmatch(r'\d+',amount) and currency=='IRR' and display_amount and
        int(amount)==int(display_amount[1].replace(',',''))*(10 if display_amount[2]=='تومان' else 1))
    if data['family']=='domestic':
        component=MoneyComponent(id=offerid+':base',component_type='tour_product',
            amount_decimal=amount if coherent else None,currency_code='IRR' if coherent else None,
            original_amount_text=display,original_unit=display_amount[2] if display_amount else None,
            canonical_unit_factor='10' if display_amount and display_amount[2]=='تومان' else '1' if display_amount else None,
            charge_basis=price_basis,mandatory=True,amount_status='known' if coherent else 'ambiguous',source_ids=[sid])
        lines=[PriceLine(id=offerid+':line',offer_id=offerid,traveler_category='unspecified',
            charge_basis=price_basis,components=[component],original_label='قیمت هر نفر' if price_basis=='per_person' else 'مبنا اعلام نشده',source_ids=[sid])]
        extras=[];advertised=display
    else:
        lines,extras,advertised=_foreign_money(data['facts'],offerid,sid)
    offer=Offer(id=offerid,tour_id=key,source_offer_id=data['source_id'] or identity,
        origin=origin,departure_scope='specified' if start else 'unknown',departure_ids=[depid],
        accommodation_option_id=accommodation_id,transport_option_id=transport_id,
        price_kind='exact' if coherent and price_basis=='per_person' else
            'indicative' if coherent or lines and data['family']=='international' else 'unknown',
        price_completeness='complete' if coherent and price_basis=='per_person' else
            'partial' if data['family']=='international' and lines else 'unknown',
        price_lines=lines,price_components=extras,advertised_price_text=advertised,
        availability_status=departure.availability_status,availability_checked_at=raw.observed_at,
        price_observed_at=raw.observed_at,booking_url=data['url'] if booking_method else None,
        booking_method=booking_method,requires_confirmation=True,
        extra_attributes={'charge_basis_evidence':display if price_basis=='per_person' else
            data.get('quantity_label') if data.get('quantity_label') else 'مبنا اعلام نشده',
            'booking_channel':'telegram' if channel_verified else None,
            'capacity_evidence':capacity},**common)
    ev(offerid,'price_lines',{'meta':meta,'facts':data['facts'] if data['family']=='international' else display},
        'meta[property^="product:"],.elementor-icon-box-content',
        'derived' if coherent or lines and data['family']=='international' else 'conflicting')
    local_today=now.astimezone(ZoneInfo('Asia/Tehran')).date().isoformat()
    reasons=[]
    if not listing:reasons.append('sitemap_only_no_primary_listing')
    if not fresh(checked,now) or not fresh(raw.observed_at,now):reasons.append('stale_or_unverified_capture')
    if not start or start.iso_date<=local_today:reasons.append('no_future_fixed_departure')
    if listing and (listing['stock']=='outofstock' or listing['sold_out']):reasons.append('listing_sold_out')
    if listing and data['family']=='domestic' and listing['stock']!='instock':reasons.append('listing_stock_unconfirmed')
    if listing and listing.get('date_conflict'):reasons.append('listing_date_conflict')
    if calendar_conflict:reasons.append('calendar_date_conflict')
    if data['family']=='domestic' and (data['stock']!='instock' or meta.get('product:availability')!='instock'):
        reasons.append('nonpositive_product_stock')
    if data['stock']=='outofstock' or meta.get('product:availability')=='outofstock':
        reasons.append('nonpositive_product_stock')
    if not booking_method:reasons.append('no_verified_product_registration')
    if not origin:reasons.append('unknown_exact_origin')
    if origin_conflict:reasons.append('needs_semantic_review')
    if not route:reasons.append('unknown_ordered_stops')
    if expected_hotels and not reviewed_stays:reasons.append('needs_stay_review')
    if not data['program']:reasons.append('missing_route_program')
    if not vehicle:reasons.append('unknown_transport')
    if data['family']=='domestic':
        if not coherent:reasons.append('price_conflict_or_missing')
    elif not lines:reasons.append('missing_international_package_rate')
    product.currently_offered=not reasons
    product.extra_attributes['qualification']=reasons
    offer.extra_attributes['qualification']=reasons
    return NormalizedTourBundle(agency=AGENCY,product=product,departures=[departure],hotels=hotels,
        accommodation_options=accommodation,transport_options=transport,offers=[offer],
        sources=sources,evidence=evidence)

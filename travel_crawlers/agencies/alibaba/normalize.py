"""Normalize only source-owned Alibaba dated choices."""
import re
from datetime import date,datetime,timezone

from travel_crawlers.catalog import content_hash
from travel_crawlers.domain import (AgencyIdentity,AccommodationOption,DateSpec,DepartureOption,
    Duration,Evidence,Hotel,ItineraryItem,Location,MoneyComponent,NormalizedTourBundle,Offer,
    PriceLine,RoomOption,SourceObservation,StayItem,TourProduct,TransportOption,TransportSegment)

AGENCY=AgencyIdentity(id='alibaba',slug='alibaba',name='Alibaba / علی‌بابا',
    website_url='https://www.alibaba.ir/',names_by_language={'fa':'علی‌بابا'})
VERSION='alibaba-normalizer-8'
FA_DIGITS=str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹')
ASCII_DIGITS=str.maketrans('۰۱۲۳۴۵۶۷۸۹','0123456789')
NUMBER_WORDS={'یک':1,'دو':2,'سه':3,'چهار':4,'پنج':5,'شش':6,'هفت':7,'هشت':8,'نه':9,'ده':10}


def _common(at,source_id):
    return dict(agency_id='alibaba',source_ids=[source_id],observed_at=at,extraction_version=VERSION)


def _date(value):
    try:date.fromisoformat(value)
    except (TypeError,ValueError):return None
    return DateSpec(original_text=value,original_calendar='gregorian',original_year=int(value[:4]),
        original_month=int(value[5:7]),original_day=int(value[8:]),iso_date=value,year_known=True,
        precision='day',conversion_method='source_iso',value_status='observed')


def _fresh(at,now):
    try:
        stamp=datetime.fromisoformat(at.replace('Z','+00:00'))
        return stamp.tzinfo is not None and 0 <= (now-stamp).total_seconds() <= 86400
    except (TypeError,ValueError):return False


def _place_name(name):
    return re.sub(r'\s*\([^()]+\)\s*$','',str(name or '')).strip()


def _location(name):
    value=_place_name(name)
    return Location(name=value,city=value)


def _mode(value):
    value=value or ''
    if 'پرواز' in value:return 'flight'
    if 'قطار' in value:return 'train'
    if any(x in value for x in ('اتوبوس','میدل باس','مینی‌بوس')):return 'bus'
    if any(x in value for x in ('خودرو','نیسان','پاترول','آفرود')):return 'car'
    if any(x in value for x in ('کشتی','ترانسفر دریایی')):return 'ferry'
    return 'unknown'


def _traveler(row):
    label=row['label']
    return 'infant' if 'نوزاد' in label else 'child' if 'کودک' in label else 'adult' if 'بزرگسال' in label else 'unspecified'


def _occupancy(label):
    return 1 if any(x in label for x in ('یک تخته','سینگل')) else 2 if any(x in label for x in ('دو تخته','دوتخته')) else 3 if '3 تخته' in label or 'سه تخته' in label else None


def _bed(label):
    if 'بدون تخت' in label:return 'without_bed'
    if 'با تخت' in label:return 'with_bed'
    return 'unknown'


def _tehran_claim(value):
    value=str(value or '')
    return bool(re.search(r'(?:^|\s)تهران(?:\s|$)|فرودگاه\s+(?:بین.?المللی\s+)?امام\s+خمینی|'
        r'فرودگاه\s+مهرآباد|میدان\s+(?:آرژانتین|آزادی)|\bIKA\b',value,re.I))


def _origin_fact(data):
    movement_labels=('زمان و محل حرکت','زمان و مکان حرکت','محل رفت')
    for row in data.get('tables') or []:
        if any(label in row['label'] for label in movement_labels) and _tehran_claim(row['value']):
            return 'تهران',row['value'],f'content.table.item[id={row["id"]}].value'
    for row in data.get('rich_texts') or []:
        hit=re.search(r'زمان و م(?:حل|کان) حرکت(?: از مبدا)?\s*:?[\s\S]{0,160}',row['text'])
        if hit and _tehran_claim(hit.group(0)):
            claim=re.split(r'(?<=[.!؟])\s',hit.group(0),maxsplit=1)[0].strip()
            return 'تهران',claim,f'content.rich-text[id={row["id"]}]'
    program=data.get('program') or []
    if program:
        first=program[0]['text']
        if (_tehran_claim(first) and re.search(
                r'(?:حرکت|سفر)[^.؟]{0,120}\sاز\s+(?:تهران|میدان|فرودگاه)|'
                r'(?<!پس\s)از\s+(?:تهران|میدان|فرودگاه)[^.؟]{0,120}(?:حرکت|آغاز)|'
                r'(?<!پس\s)از\s+تهران\s+به\s+',first)):
            return 'تهران',first,f'content.simple-block[id={program[0]["id"]}].description'
    transport=data.get('transport_description') or ''
    if re.search(r'مسیر\s+تهران\s*[-–—]\s*.+?\s*[-–—]\s*تهران',transport):
        return 'تهران',transport,'attributes.transportDescription'
    returning=next((row for row in program if 'بازگشت به تهران' in row['text']),None)
    if returning and 'رفت و برگشت' in transport:
        return 'تهران',transport+' | '+returning['text'],(
            f'attributes.transportDescription + content.simple-block[id={returning["id"]}].description')
    return None,None,None


def _structured_route(data):
    candidates=[(row['value'],f'content.table.item[id={row["id"]}].value') for row in data.get('tables') or []
        if row['label'] in {'مدت سفر','مدت سفر و مسیر'}]
    candidates.append((data.get('transport_description') or '','attributes.transportDescription'))
    for value,path in candidates:
        hit=re.search(r'تهران\s*[-–—]\s*([^|؛:]+?)\s*[-–—]\s*تهران',value)
        if not hit:continue
        names=[part.strip() for part in re.split(r'\s*[-–—]\s*',hit.group(1)) if part.strip()]
        if names:return names,value,path
    return [],None,None


def _night_count(value):
    normalized=str(value).translate(ASCII_DIGITS)
    return int(normalized) if normalized.isdigit() else NUMBER_WORDS.get(str(value))


def _stay_claims(data):
    sources=[(part,'attributes.stayDescription') for part in re.split(r'\s*\+\s*',data.get('stay_description') or '')]
    claims=[]
    pattern=re.compile(r'(?:اقامت\s+)?(?P<n>[۰-۹0-9]+|یک|دو|سه|چهار|پنج|شش|هفت|هشت|نه|ده)\s*شب(?:\s+اقامت)?(?:\s+در)?\s+(?P<name>.+)')
    def add(value,path):
        hit=pattern.search(value)
        if not hit or any(word in hit['name'] for word in ('اتوبوس','وسیله نقلیه','مسیر')):return
        nights=_night_count(hit['n']);name=hit['name'].strip(' .،؛')
        if nights is not None and name and (nights,name) not in {(x[0],x[1]) for x in claims}:
            claims.append((nights,name,value,path))
    for value,path in sources:add(value,path)
    if not claims:
        for row in data.get('rich_texts') or []:
            for index,item in enumerate(row.get('items') or []):add(item,f'content.rich-text[id={row["id"]}].items[{index}]')
    return claims


def _group(raw,now):
    data=raw.payload['record'];identity=data['source_id'];key='alibaba:group:'+identity
    source_id=key+':source';common=_common(raw.observed_at,source_id)
    source_url=raw.reference.source_url
    source=SourceObservation(id=source_id,agency_id='alibaba',source_url=source_url,
        observed_at=raw.observed_at,source_type='api',content_hash=content_hash(data),raw_payload=data)
    evidence=[]
    def ev(entity,field,value,path,status='observed'):
        evidence.append(Evidence(id=key+':e:'+str(len(evidence)),entity_id=entity,field_path=field,
            source_id=source_id,json_path=path,raw_value=value,extraction_method='alibaba_api_review',
            value_status=status,observed_at=raw.observed_at))
    review=data.get('review') if data.get('review_status')=='reviewed' else None
    program=data['program']
    stops=[]
    if review:
        for index,item in enumerate(review['stops']):
            stops.append(Location(name=item['name']))
            ev(key,f'destination_stops[{index}]',item['evidence'],f'content.simple-block[id={item["block_id"]}]','derived')
    origin_name,origin_claim,origin_path=_origin_fact(data)
    origin=_location(origin_name) if origin_name else None
    if origin:ev(key,'origin_options[0]',origin_claim,origin_path,'derived')
    structured_names,structured_claim,structured_path=_structured_route(data)
    if not stops and structured_names:
        for index,name in enumerate(structured_names):
            stops.append(Location(name=name))
            ev(key,f'destination_stops[{index}]',structured_claim,structured_path,'derived')
    route_names=[x.name for x in stops]
    returns=bool(origin and (route_names and route_names[-1]=='تهران' or any('بازگشت به تهران' in x['text'] for x in program)))
    if returns and route_names and route_names[-1]=='تهران':stops=stops[:-1]
    departures=[];offers=[]
    local_today=now.date()
    available_dates=[];future_dates=[];departure_rejections={}
    for departure in data['departures']:
        start,end=_date(departure['start']),_date(departure['end'])
        did=key+':departure:'+departure['id']
        capacity=departure.get('capacity') if isinstance(departure.get('capacity'),int) else data['capacity']
        date_reasons=[]
        valid_dates=bool(start and end and date.fromisoformat(end.iso_date)>=date.fromisoformat(start.iso_date))
        if not valid_dates:date_reasons.append('invalid_departure_date')
        elif date.fromisoformat(start.iso_date)<local_today:date_reasons.append('past_departure')
        if capacity==0:date_reasons.append('sold_out_zero_capacity')
        elif not isinstance(capacity,int) or capacity<0:date_reasons.append('capacity_unknown')
        if not any(rate['components'] for rate in departure['prices']):date_reasons.append('departure_price_missing')
        status='sold_out' if 'sold_out_zero_capacity' in date_reasons else ('expired' if 'past_departure' in date_reasons else
            ('available' if not date_reasons else 'unknown'))
        departure_rejections[departure['id']]=date_reasons
        if valid_dates and date.fromisoformat(start.iso_date)>=local_today:future_dates.append((departure,date_reasons))
        nights=(date.fromisoformat(end.iso_date)-date.fromisoformat(start.iso_date)).days if valid_dates else None
        duration=Duration(days=nights+1 if nights is not None else None,nights=nights,
            original_text=f'{nights+1} روز و {nights} شب' if nights is not None else None)
        departures.append(DepartureOption(id=did,tour_id=key,source_departure_id=departure['id'],
            schedule_type='fixed',start=start,end=end if valid_dates else None,duration=duration,availability_status=status,
            maximum_participants=capacity if isinstance(capacity,int) and capacity>0 else None,
            extra_attributes={'qualification':date_reasons,'source_capacity':capacity},**common))
        if status=='available':available_dates.append(departure)
        for rate in departure['prices']:
            oid=key+':offer:'+departure['id']+':'+rate['id']
            components=[MoneyComponent(id=oid+':money:'+part['id'],component_type='package',
                amount_decimal=part['amount'],currency_code=part['currency'],
                original_amount_text=part['amount']+' '+part['currency'],charge_basis='per_person',
                mandatory=True,included_in_displayed_total=False,amount_status='known',source_ids=[source_id])
                for part in rate['components']]
            line=PriceLine(id=oid+':line',offer_id=oid,traveler_category=_traveler(rate),
                age_min=rate['age_min'],age_max=rate['age_max'],bed_requirement=_bed(rate['label']),
                room_occupancy=_occupancy(rate['label']),
                charge_basis='per_person',quantity_constraints={'source_position':rate['position']} if rate['position'] is not None else {},
                components=components,original_label=rate['label'],source_ids=[source_id])
            current=status=='available' and bool(components)
            offers.append(Offer(id=oid,tour_id=key,source_offer_id=rate['id'],departure_scope='specified',
                departure_ids=[did],price_kind='indicative' if components else 'unknown',
                price_completeness='complete' if components else 'unknown',price_lines=[line],
                advertised_price_text=' + '.join(x.original_amount_text for x in components),
                availability_status='on_request' if current else status,availability_checked_at=raw.observed_at,
                capacity=capacity if isinstance(capacity,int) and capacity>0 else None,
                valid_until=departure['end'],price_observed_at=raw.observed_at,booking_url=source_url if current else None,
                booking_method='source_passenger_selection' if current else None,requires_confirmation=True,
                extra_attributes={'display_label':rate['label'],
                    'booking_signal':'future populated rate and positive source capacity; remaining seats not published',
                    'qualification':date_reasons},**common))
            ev(oid,'price_lines',rate,f'group_tour_dates[{departure["id"]}].prices[{rate["id"]}]')
            ev(oid,'price_lines[0].bed_requirement',rate['label'],
                f'group_tour_dates[{departure["id"]}].prices[{rate["id"]}].title','derived')
            ev(oid,'price_lines[0].room_occupancy',rate['label'],
                f'group_tour_dates[{departure["id"]}].prices[{rate["id"]}].title','derived')
    # Product duration follows the longest exact departure; source_duration is nights in observed API.
    exact=[x.duration for x in departures if x.duration.days is not None]
    duration=exact[0] if exact and all((x.days,x.nights)==(exact[0].days,exact[0].nights) for x in exact) else Duration(original_text=data['card_description'])
    itinerary=[ItineraryItem(sequence=i,day_number=i+1,title=x['title'],description=x['text']) for i,x in enumerate(program)]
    transport=[];transport_id=None
    mode=_mode(data['transport_description'])
    if data['transport_description']:
        transport_id=key+':transport'
        transport=[TransportOption(id=transport_id,tour_id=key,name=data['transport_description'],
            segments=[TransportSegment(id=transport_id+':0',sequence=0,mode=mode,original_text=data['transport_description'])],
            included_in_package=True,**common)]
        for offer in offers:offer.transport_option_id=transport_id
    hotels=[];stays=[]
    accommodation_id=None
    stay_claims=_stay_claims(data)
    for index,(nights,raw_name,claim,path) in enumerate(stay_claims):
        name=re.sub(r'^(?:هتل|اقامتگاه)\s*','',raw_name).strip()
        hid=key+':hotel:'+str(index)
        city=next((x for x in route_names if x and x in name),None)
        star=re.search(r'([۱-۵1-5])\s*ستاره',name)
        hotels.append(Hotel(id=hid,source_hotel_id=str(index),name=name,
            location=Location(name=city,city=city) if city else None,
            property_type='hotel' if 'هتل' in raw_name else 'lodging',
            star_rating=float(star[1].translate(str.maketrans('۱۲۳۴۵','12345'))) if star else None,
            star_rating_source=star[0] if star else None,**common))
        stays.append(StayItem(hotel_id=hid,nights=nights,meal_plan_description=data['meal_description']))
        ev(hid,'stay_items',claim,path,'derived')
    accommodations=[]
    if stays:
        accommodation_id=key+':accommodation'
        accommodations=[AccommodationOption(id=accommodation_id,tour_id=key,stay_items=stays,
            selection_mode='fixed',substitution_policy='source may substitute equal-class lodging' if ' / ' in data['stay_description'] else None,**common)]
        for offer in offers:offer.accommodation_option_id=accommodation_id
    reasons=[]
    if not _fresh(raw.observed_at,now):reasons.append('stale_listing_evidence')
    if data.get('review_status')!='reviewed':reasons.append('needs_semantic_review')
    if not origin:reasons.append('unknown_exact_origin')
    if not stops:reasons.append('unknown_ordered_stops')
    if not data['transport_description'] or mode=='unknown':reasons.append('unknown_transport')
    if not future_dates:reasons.append('no_future_fixed_departure')
    if future_dates and all('sold_out_zero_capacity' in row_reasons for _,row_reasons in future_dates):
        reasons.append('sold_out_all_future_departures')
    if future_dates and all('departure_price_missing' in row_reasons for _,row_reasons in future_dates):
        reasons.append('no_priced_future_departure')
    if not any(o.booking_method for o in offers):reasons.append('no_enabled_booking_choice')
    if data['source_duration'] and data['source_duration']>0 and not stays:reasons.append('unknown_accommodation_ownership')
    current=not reasons
    for offer in offers:
        if not current and offer.availability_status!='expired':offer.availability_status='unknown';offer.booking_url=None;offer.booking_method=None
        offer.extra_attributes['qualification']=reasons
    listing_url=source_url
    product=TourProduct(id=key,source_tour_id=identity,canonical_url=source_url,source_urls=[source_url],
        title=data['title'],summary=data['card_description'],description=data['description'],language='fa',
        tour_type='group_tour',origin_options=[origin] if origin else [],destination_stops=stops,
        route_order_known=bool(review or structured_names),return_destination=origin if returns else None,duration=duration,
        group_or_private='group',guided=True,group_size_max=data['capacity'] if isinstance(data['capacity'],int) and data['capacity']>0 else None,
        itinerary=itinerary,publication_status='listed',listing_visibility='visible',currently_offered=current,
        listing_checked_at=raw.observed_at,current_listing_urls=[listing_url] if current else [],source_updated_at=data['updated_at'],
        extra_attributes={'qualification':reasons,'review_status':data['review_status'],'source_family':'group',
            'departure_rejections':departure_rejections},**common)
    ev(key,'currently_offered',{'departures':len(available_dates),'capacity':data['capacity']},'group_tour_dates','derived')
    return NormalizedTourBundle(agency=AGENCY,product=product,departures=departures,hotels=hotels,
        accommodation_options=accommodations,transport_options=transport,offers=offers,sources=[source],evidence=evidence)


def _package(raw,now):
    data=raw.payload['record'];search=data['search'];identity=data['source_id']
    hotel=data['hotel'];nights=(date.fromisoformat(search['end'])-date.fromisoformat(search['start'])).days
    key='alibaba:package:'+':'.join((search['origin_slug'],search['destination_slug'],str(nights),str(hotel['id'])))
    choice=key+':choice:'+':'.join((search['start'],search['end'],str(search.get('party') or 'unknown')))
    source_id=choice+':source';common=_common(raw.observed_at,source_id)
    source=SourceObservation(id=source_id,agency_id='alibaba',source_url=raw.reference.source_url,
        observed_at=raw.observed_at,source_type='api',content_hash=content_hash(data),raw_payload=data)
    start,end=_date(search['start']),_date(search['end'])
    duration=Duration(days=nights+1,nights=nights,original_text=f'{nights+1} روز و {nights} شب')
    origin=_location(search['origin_name']);destination=_location(search['destination_name'])
    did=choice+':departure'
    current=bool(start and date.fromisoformat(start.iso_date)>=now.date() and
        data['person_price'] and data['selection_id']) and _fresh(raw.observed_at,now)
    departure=DepartureOption(id=did,tour_id=key,source_departure_id=search['start']+':'+search['end'],
        schedule_type='fixed',start=start,end=end,duration=duration,
        availability_status='available' if current else 'unknown',**common)
    hid=key+':hotel'
    rooms=[RoomOption(id=choice+':room:'+str(i),name=x.get('name'),room_type=x.get('room')) for i,x in enumerate(data['rooms'])]
    stay=StayItem(hotel_id=hid,nights=nights,room_options=rooms,
        meal_plan=data['rooms'][0].get('boardCode') if len(data['rooms'])==1 else None,
        meal_plan_description=data['rooms'][0].get('board') if len(data['rooms'])==1 else None)
    accommodation_id=choice+':accommodation'
    accommodation=AccommodationOption(id=accommodation_id,tour_id=key,stay_items=[stay],selection_mode='fixed',**common)
    transport_id=choice+':transport'
    transport=TransportOption(id=transport_id,tour_id=key,name='پرواز',segments=[TransportSegment(
        id=transport_id+':0',sequence=0,mode='flight',origin=origin,destination=destination,
        original_text='انتخاب پرواز در مرحله بعد')],selection_required=True,**common)
    oid=choice+':offer';money=MoneyComponent(id=oid+':money',component_type='package',amount_decimal=data['person_price'],
        currency_code='IRR',original_amount_text=data['person_price']+' ریال',charge_basis='per_person',mandatory=True,
        included_in_displayed_total=False,amount_status='known',source_ids=[source_id])
    party=str(search.get('party') or '').translate(FA_DIGITS)
    guaranteed=data.get('price_guaranteed') is True
    if guaranteed:
        price_label=f'قیمت قطعی هر نفر (جستجوی {party} بزرگسال)' if party else 'قیمت قطعی هر نفر'
    else:
        price_label=f'قیمت لحظه‌ای هر نفر (جستجوی {party} بزرگسال) — قابل تغییر' if party else 'قیمت لحظه‌ای هر نفر — قابل تغییر'
    fixed_party=str(search.get('party') or '').translate(ASCII_DIGITS)
    fixed_count=int(fixed_party) if fixed_party.isdigit() and int(fixed_party)>0 else None
    line=PriceLine(id=oid+':line',offer_id=oid,traveler_category='adult',charge_basis='per_person',components=[money],
        quantity_constraints={'fixed_count':fixed_count} if fixed_count else {},
        original_label=price_label,source_ids=[source_id])
    reasons=[] if current else ['stale_or_unverified_search_choice']
    offer=Offer(id=oid,tour_id=key,source_offer_id=data['selection_id'],departure_scope='specified',departure_ids=[did],
        origin=origin,accommodation_option_id=accommodation_id,transport_option_id=transport_id,
        price_kind='exact' if guaranteed else 'indicative',
        price_completeness='complete',price_lines=[line],advertised_price_text=data['person_price']+' ریال برای هر نفر',
        availability_status='available' if current else 'unknown',availability_checked_at=raw.observed_at,
        valid_until=None,price_observed_at=raw.observed_at,booking_url=raw.reference.source_url if current else None,
        booking_method='source_room_selection' if current else None,requires_confirmation=True,
        extra_attributes={'display_label':' · '.join(dict.fromkeys(x for room in data['rooms']
                for x in (room.get('name'),room.get('board')) if x)),
            'source_total_price':data['total_price'],'source_party':search['party'],
            'source_origin_name':search.get('source_origin_name'),
            'source_destination_name':search.get('source_destination_name'),
            'price_guaranteed':data['price_guaranteed'],'qualification':reasons},**common)
    product=TourProduct(id=key,source_tour_id=identity,canonical_url=raw.reference.source_url,
        source_urls=[raw.reference.source_url],title=f'تور {_place_name(search["origin_name"])} به {_place_name(search["destination_name"])} · {hotel["name"]}',
        language='fa',tour_type='package',origin_options=[origin],destination_stops=[destination],route_order_known=True,
        return_destination=origin,duration=duration,publication_status='listed',listing_visibility='visible',currently_offered=current,
        listing_checked_at=raw.observed_at,current_listing_urls=[raw.reference.source_url] if current else [],
        images=[{'url':hotel['imageURL']}] if hotel.get('imageURL') else [],
        extra_attributes={'qualification':reasons,'source_family':'dated_hotel_package',
            'search_grouping':'product_options',
            'card_family_id':'alibaba:package-family:'+':'.join((search['origin_slug'],search['destination_slug'],str(nights))),
            'card_family_title':f'تور {_place_name(search["origin_name"])} به {_place_name(search["destination_name"])} · {nights} شب',
            'card_family_axes':['date','hotel','price']},**common)
    hotel_entity=Hotel(id=hid,source_hotel_id=str(hotel['id']),name=hotel['name'],
        names_by_language={'en':hotel['englishName']} if hotel.get('englishName') else {},
        location=Location(name=hotel.get('city'),city=hotel.get('city'),address=hotel.get('address')),
        property_type=hotel.get('category'),star_rating=hotel.get('star'),star_rating_source='hotel result row',
        images=[{'url':hotel['imageURL']}] if hotel.get('imageURL') else [],**common)
    evidence=[Evidence(id=choice+':e:0',entity_id=oid,field_path='price_lines',source_id=source_id,
        json_path='plpItems[].personPrice',raw_value={'personPrice':data['person_price'],'totalPrice':data['total_price']},
        extraction_method='alibaba_api_review',value_status='observed',observed_at=raw.observed_at),
        Evidence(id=choice+':e:1',entity_id=key,field_path='currently_offered',source_id=source_id,
        json_path='plpItems[].selectedAccommodations',raw_value={'selection':bool(data['selection_id']),'expiration':search['expiration']},
        extraction_method='alibaba_api_review',value_status='derived',observed_at=raw.observed_at)]
    return NormalizedTourBundle(agency=AGENCY,product=product,departures=[departure],hotels=[hotel_entity],
        accommodation_options=[accommodation],transport_options=[transport],offers=[offer],sources=[source],evidence=evidence)


def package_group_key(record):
    search=record['search'];hotel=record['hotel']
    nights=(date.fromisoformat(search['end'])-date.fromisoformat(search['start'])).days
    return ':'.join((search['origin_slug'],search['destination_slug'],str(nights),str(hotel['id'])))


def merge_package_bundles(bundles):
    if not bundles:raise ValueError('empty_alibaba_package_group')
    if len({bundle.product.id for bundle in bundles})!=1:raise ValueError('alibaba_package_group_mismatch')
    first=bundles[0];products=[bundle.product for bundle in bundles]
    source_ids=list(dict.fromkeys(source_id for product in products for source_id in product.source_ids))
    current=any(product.currently_offered is True for product in products)
    reasons=[] if current else list(dict.fromkeys(reason for product in products
        for reason in product.extra_attributes.get('qualification',[])))
    product=first.product.model_copy(update={
        'source_ids':source_ids,
        'observed_at':max((x.observed_at for x in products if x.observed_at),default=None),
        'currently_offered':current,
        'listing_checked_at':max((x.listing_checked_at for x in products if x.listing_checked_at),default=None),
        'current_listing_urls':list(dict.fromkeys(url for x in products for url in x.current_listing_urls)),
        'extra_attributes':{**first.product.extra_attributes,'qualification':reasons,
            'source_row_count':len(bundles)},
    })
    def entities(name):
        found={}
        for bundle in bundles:
            for entity in getattr(bundle,name):
                if entity.id not in found:found[entity.id]=entity
                elif name=='hotels':
                    previous=found[entity.id]
                    found[entity.id]=previous.model_copy(update={
                        'source_ids':list(dict.fromkeys([*previous.source_ids,*entity.source_ids])),
                        'observed_at':max(x for x in (previous.observed_at,entity.observed_at) if x),
                    })
        return list(found.values())
    return NormalizedTourBundle(agency=first.agency,product=product,
        departures=entities('departures'),hotels=entities('hotels'),
        accommodation_options=entities('accommodation_options'),transport_options=entities('transport_options'),
        offers=entities('offers'),sources=entities('sources'),evidence=entities('evidence'))


def normalize(raw,*,now=None):
    now=now or datetime.now(timezone.utc)
    data=raw.payload.get('record')
    if not isinstance(data,dict) or data.get('version') not in {'alibaba-api-1','alibaba-api-2','alibaba-api-3'}:raise ValueError('recapture_required')
    return _group(raw,now) if data.get('family')=='group' else _package(raw,now) if data.get('family')=='package' else (_ for _ in ()).throw(ValueError('alibaba_family_unknown'))

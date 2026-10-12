"""Source-specific deterministic normalization and conservative publication gate."""
import hashlib
import re
from datetime import datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo
import jdatetime
from travel_crawlers.catalog import content_hash
from travel_crawlers.domain import (
 AgencyIdentity, NormalizedTourBundle, TourProduct, Location, Duration, DateSpec,
 DepartureOption, Hotel, AccommodationOption, StayItem, TransportOption, TransportSegment,
 Offer, PriceLine, MoneyComponent, SourceObservation, Evidence, ItineraryItem, Policies, Service)

from .narratives import review_for, ordered_stops, reviewed_stays, vehicle_only_nights

AGENCY=AgencyIdentity(id='dalahoo',slug='dalahoo',name='Dalahoo / دالاهو',website_url='https://dalahoo.com/')
VERSION='dalahoo-normalizer-8'
DIGITS=str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','01234567890123456789')

def plain(value):
    return re.sub(r'\s+',' ',value.translate(DIGITS).replace('\u200c',' ')).strip()

def date_spec(value):
    m=re.search(r'(?<!\d)(1[34]\d{2})/(\d{1,2})/(\d{1,2})(?!\d)',plain(value))
    if not m:
        return None
    try:
        y,mo,day=map(int,m.groups());iso=jdatetime.date(y,mo,day).togregorian().isoformat()
    except ValueError:
        return None
    return DateSpec(original_text=m[0],original_calendar='jalali',original_year=y,original_month=mo,original_day=day,
                    iso_date=iso,year_known=True,precision='day',conversion_method='jdatetime',value_status='derived')

def fresh(value,now):
    try:
        dt=datetime.fromisoformat(value)
        return dt.tzinfo is not None and 0<=(now-dt).total_seconds()<=86400
    except (TypeError,ValueError):
        return False

def route(data):
    """Only reviewed complete narrative patterns authorize a filterable ordered route.

    New prose remains in the daily program; it cannot silently acquire a route.
    These rules apply across execution IDs, and require the whole ordered sequence.
    """
    review=review_for(data)
    if review:return ordered_stops(review),review['return_destination'],review['id']
    program=' '.join(plain(p['text']) for p in data['program'])
    origin=next((plain(g['value']) for g in data['glance'] if plain(g['label']) in {'محل حرکت','محل برگزاری'}),'')
    digest=hashlib.sha256(program.encode()).hexdigest()
    patterns=[r'به\s+سوی فیروزکوه',r'به سمت شیرگاه',r'به جنگل و دریاچه برنجستانک',r'به تهران برمی گردیم']
    offsets=[re.search(p,program) for p in patterns]
    if digest=='5c2b8bed459bac61e41b49680e701dc2e5d3ae73251b0c543bc08c1a0c065341' and len(data['program'])==1 and all(offsets) and [m.start() for m in offsets]==sorted(m.start() for m in offsets):
        # Reject inserted unsupported movement clauses: reviewed passage is retained in full.
        known=['فیروزکوه','شیرگاه','برنجستانک','وسایل نقلیه','تهران']
        moves=re.findall(r'(?:به سمت|به سوی|به\s+سوی)\s+([^،.]{1,80})',program)
        if all(any(k in move for k in known) for move in moves):
            return ['فیروزکوه','شیرگاه','جنگل برنجستانک','دریاچه برنجستانک'],'تهران','branjestan-program-v1'
    if digest=='438f401522ef26615fa9b1404a91e89c7d9c0ae467466d253a0f134c6634ac90' and len(data['program'])==1 and origin.startswith('خانه تاریخی صدراعظم') and all(
        x in program for x in ['توی خانه تاریخی صدراعظم','از خانه تاریخی صدراعظم خداحافظی']):
        return ['خانه تاریخی صدراعظم'],None,'onsite-sadr-program-v1'
    return [],None,None

def program_description(day):
    parts=day.get('parts') or []
    if parts and all('display_lines' in part for part in parts):
        return '\n'.join(line for part in parts for line in part['display_lines'])
    return day['text']

def normalize(raw, *, now=None):
    now=now or datetime.now(timezone.utc)
    d=raw.payload['detail'];listing=raw.payload.get('listing');at=raw.observed_at
    if raw.reference.agency_id!='dalahoo' or d['source_id']!=raw.reference.source_key:
        raise ValueError('Dalahoo normalization identity mismatch')
    key=f'dalahoo:{raw.reference.source_key}';sid=key+':detail:'+content_hash(d)[:16]
    source=SourceObservation(id=sid,agency_id='dalahoo',source_url=raw.reference.source_url,observed_at=at,
        source_type='detail_page',content_hash=content_hash(d),raw_payload=d)
    sources=[source];evidence=[]
    for indexed in raw.payload.get('sitemap',[]):
        sources.append(SourceObservation(id=key+':sitemap:'+content_hash(indexed)[:16],agency_id='dalahoo',
            source_url=indexed['sitemap_url'],observed_at=indexed['checked_at'],source_type='document',
            content_hash=indexed['hash'],raw_payload=indexed))
    common={'agency_id':'dalahoo','source_ids':[sid],'observed_at':at,'extraction_version':VERSION}
    def ev(entity,field,value,selector,*,source_id=sid,observed=at,status='observed',derivation=None):
        evidence.append(Evidence(id=key+':e:'+str(len(evidence)),entity_id=entity,field_path=field,source_id=source_id,
            selector=selector,raw_value=value,extraction_method='dalahoo_dom_rules',observed_at=observed,value_status=status,derivation=derivation))
    glance={plain(g['label']):g['value'] for g in d['glance']}
    if 'محل برگزاری' in glance:
        glance.setdefault('محل حرکت',glance['محل برگزاری'])
        glance.setdefault('زمان حرکت',glance.get('شروع پذیرش',''))
        glance.setdefault('زمان بازگشت',glance.get('پایان برنامه',''))
    movement=glance.get('زمان حرکت','');start=date_spec(movement)
    program=d['program'];end=date_spec(program[-1]['date']) if program else None
    primary=plain(d['primary']);duration_text=glance.get('مدت') or d['primary']
    dm=re.search(r'(\d+(?:\.\d+)?)\s*روزه',plain(duration_text))
    days=int(dm[1]) if dm and Decimal(dm[1])==int(Decimal(dm[1])) else (1 if 'یک روزه' in primary else None)
    daytrip='یک روزه' in primary or 'نیم روزه' in primary
    nightparts=[int(n) for n in re.findall(r'(\d+)\s*شب',plain(glance.get('اقامت','')))]
    nights=sum(nightparts) if nightparts else (0 if daytrip else None)
    duration=Duration(days=days,nights=nights,original_text=duration_text)
    review=review_for(d)
    names,returned,route_rule=route(d)
    stops=[Location(id=key+f':stop:{i}',name=n,aliases=review.get('aliases',{}).get(n,[]) if review else []) for i,n in enumerate(names)]
    origin=Location(name=glance['محل حرکت'],address=glance['محل حرکت']) if glance.get('محل حرکت') else None
    if origin and origin.name.startswith('خانه تاریخی صدراعظم'):
        origin.aliases=[origin.name]
        origin.name='خانه تاریخی صدراعظم'
        # City is explicitly stated in this same venue's information section.
        if any('در تهران' in s['text'] for s in d['sections']): origin.city='تهران'
    itinerary=[ItineraryItem(sequence=i,day_number=int(p['day']) if p['day'].isdigit() and int(p['day'])>0 else None,
                             date=date_spec(p['date']),description=program_description(p))
               for i,p in enumerate(program)]
    texts='\n'.join(s['text'] for s in d['sections'])
    product=TourProduct(id=key,source_tour_id=raw.reference.source_key,title=d['title'],canonical_url=raw.reference.source_url,
        source_urls=[raw.reference.source_url],language='fa',description=texts,summary=d['primary'],duration=duration,
        origin_options=[origin] if origin else [],destination_stops=stops,route_order_known=bool(route_rule),
        return_destination=Location(name=returned,city=returned) if returned else None,itinerary=itinerary,
        currently_offered=False,publication_status='listed' if listing else 'unknown',
        extra_attributes={'source_sections':d['sections'],'qualification':[],'route_rule':route_rule,
                          'semantic_review':review,'normalization_status':'reviewed' if route_rule else 'needs_semantic_review',
                          'fractional_days':dm[1] if dm and days is None else None},**common)
    ev(key,'origin_options',glance.get('محل حرکت'),'.inaglance .right .row')
    ev(key,'destination_stops',program,'.itinerary',status='derived' if route_rule else 'unavailable',derivation=route_rule)
    ev(key,'duration',duration_text,'.tripline,.inaglance')
    ev(key,'itinerary',program,'.itinerary .eachday')
    stamp=None
    if start:
        match=re.search(r'ساعت\s+(\d{1,2}:\d{2})',plain(movement))
        if match:
            try:stamp=datetime.fromisoformat(start.iso_date+'T'+match[1]).replace(tzinfo=ZoneInfo('Asia/Tehran')).isoformat()
            except ValueError:pass
    depid=key+':departure'
    status='limited' if 'محدود' in primary else 'available' if 'موجود' in primary else 'unknown'
    negative=re.search(r'ظرفیت\s*تکمیل|تکمیل ظرفیت|لغو شده|ثبت نام بسته|این تور برگزار شده|تاریخ اجرا یا ثبت.?نام این تور گذشته',primary+' '+texts+' '+(listing.get('text','') if listing else ''))
    if negative:status='sold_out'
    if start and start.iso_date<now.date().isoformat():status='expired'
    departure=DepartureOption(id=depid,tour_id=key,start=start,end=end,schedule_type='fixed' if start else 'unknown',
        start_datetime=stamp,timezone='Asia/Tehran' if stamp else None,duration=duration,availability_status=status,**common)
    ev(depid,'start',movement,'.inaglance .right .row',status='derived' if start else 'unavailable',derivation='Explicit Jalali year; jdatetime; stated local time Asia/Tehran')
    # Explicit primary mode; no guessing bus from tourist vehicle or airport transfer.
    mode_text=glance.get('وسیله نقلیه اصلی','')
    mode='bus' if any(x in plain(mode_text) for x in ['اتوبوس','مینی بوس','میدل باس']) else 'flight' if 'هواپیما' in mode_text else 'train' if 'قطار' in mode_text else 'unknown'
    if mode=='unknown' and mode_text and 'وسیل' in plain(mode_text):
        if 'مینی بوس' in primary:mode='bus'
    if not mode_text and 'پیاده' in plain(glance.get('درجه سختی','')):mode='walking';mode_text=glance['درجه سختی']
    if review and not mode_text and review.get('included_mode')=='walking':
        mode='walking';mode_text=' '.join(p['text'] for p in program)
    no_transport=bool(review and review.get('transport_not_applicable') and
                      plain(glance.get('وسیله نقلیه اصلی','')) in {'','ندارد'} and
                      plain(glance.get('وسیله نقلیه محلی','')) in {'','ندارد'})
    if no_transport:
        mode_text=''
        product.extra_attributes['transport_applicability']='not_applicable_onsite'
    transport=[];tid=None
    if mode_text:
        tid=key+':transport'
        transport=[TransportOption(id=tid,tour_id=key,included_in_package=True,selection_required=False,
            segments=[TransportSegment(id=tid+':0',sequence=0,mode=mode,origin=origin,departure_datetime=stamp,
                                       vehicle_type=mode_text,original_text=mode_text)],**common)]
        local=glance.get('وسیله نقلیه محلی','')
        if local:
            local_modes=[]
            if any(x in plain(local) for x in ['اتوبوس','مینی بوس']):local_modes.append('bus')
            if any(x in plain(local) for x in ['جیپ','سواری']):local_modes.append('car')
            local_mode=local_modes[0] if len(local_modes)==1 else 'unknown'
            transport[0].segments.append(TransportSegment(id=tid+':1',sequence=1,direction='transfer',
                mode=local_mode,vehicle_type=local,original_text=local))
        for additional in review.get('additional_modes',[]) if review else []:
            index=len(transport[0].segments)
            transport[0].segments.append(TransportSegment(id=tid+':'+str(index),sequence=index,
                direction='transfer',mode='bus' if additional=='bus' else 'other',
                vehicle_type='بی آر تی' if additional=='bus' else 'تله کابین',
                original_text=' '.join(p['text'] for p in program)))
        ev(tid,'segments',{'primary':mode_text,'local':local},'.inaglance .right .row')
    hotels=[];stays=[];aid=None;group=dict(d['hotel_group'])
    group['complete']=bool(group['complete'] and group['expected']==len(group['members']) and group['members'] and all(h['name'] and h['city'] and h['nights'].isdigit() for h in group['members']))
    if group['complete']:
        for i,h in enumerate(group['members']):
            hid=key+f':hotel:{i}'
            hotels.append(Hotel(id=hid,name=h['name'],property_type='cruise' if 'کروز' in h['name'] else 'resort' if 'ریزورت' in h['name'] else 'hotel',location=Location(name=h['city'],city=h['city']),
                                star_rating=h['stars'],star_rating_source='source_star_icons' if h['stars'] else None,**common))
            stays.append(StayItem(hotel_id=hid,nights=int(h['nights'])))
            ev(hid,'name',h,h['selector'])
    else:
        interpreted=reviewed_stays(d,review,glance)
        for i,h in enumerate(interpreted):
            hid=key+f':hotel:{i}'
            hotels.append(Hotel(id=hid,name=h['name'],property_type=h['property_type'],
                location=Location(name=h['location']),star_rating=h['stars'],
                star_rating_source='source_text' if h['stars'] else None,**common))
            stays.append(StayItem(hotel_id=hid,nights=h['nights']))
            ev(hid,'name',h['cell'],'.tableres2',status='derived',
               derivation=review['id']+'; owned stay cell and labelled nights; responsive repetition ignored')
    accommodation=[]
    if stays:
        aid=key+':accommodation'
        accommodation=[AccommodationOption(id=aid,tour_id=key,selection_mode='category' if not group['complete'] and any(not h['named'] for h in interpreted) else 'fixed',stay_items=stays,
            substitution_policy=texts if 'جایگزین' in texts else None,**common)]
        if nights is None and group['complete']:
            # Accommodation nights only; do not infer flight nights.
            product.extra_attributes['hotel_nights']=sum(s.nights for s in stays)
        ev(aid,'stay_items',group if group['complete'] else glance.get('اقامت'), '#tb_hotel' if group['complete'] else '.tableres2,.inaglance')
    offerid=key+':offer';lines=[]
    def component(label,value,i,basis='unknown',kind='package'):
        v=plain(value);m=re.search(r'(\d[\d,]*)\s*(تومان|ریال|دلار|یورو)',v)
        free=kind=='package' and v=='رایگان'
        currency={'تومان':'IRR','ریال':'IRR','دلار':'USD','یورو':'EUR'}
        return MoneyComponent(id=offerid+':component:'+str(i),component_type=kind,
            amount_decimal=str(int(m[1].replace(',',''))*(10 if m[2]=='تومان' else 1)) if m else '0' if free else None,
            currency_code=currency[m[2]] if m else 'IRR' if free else None,original_amount_text=m[1] if m else value,
            original_unit=m[2] if m else None,canonical_unit_factor='10' if m and m[2]=='تومان' else '1' if m else None,
            charge_basis=basis,mandatory=True if kind=='package' else None,amount_status='known' if m or free else 'unavailable' if 'امکان ثبت نام نیست' in v else 'unpriced',
            conditions=label+' · '+value,source_ids=[sid])
    rawrates=group['rates']
    price=glance.get('قیمت','');person=d['booking'].get('per_person','')
    if not rawrates and person:
        rawrates=[{'label':'قیمت هر نفر','value':person,'selector':'#information_form #cspan_show'}]
    for i,r in enumerate(rawrates):
        label=plain(r['label']);basis='per_person' if 'هر نفر' in label else 'unknown'
        comp=component(r['label'],r['value'],i,basis)
        occ=re.search(r'اتاق\s*(\d)\s*تخته',label)
        line=PriceLine(id=offerid+':line:'+str(i),offer_id=offerid,original_label=r['label'],charge_basis=basis,
            room_occupancy=int(occ[1]) if occ else None,traveler_category='child' if 'کودک' in label else 'unspecified',
            bed_requirement='extra_bed' if 'تخت اضافه' in label else 'without_bed' if 'بدون تخت' in label else 'unknown',
            components=[comp],source_ids=[sid])
        lines.append(line);ev(line.id,'components',r,r['selector'])
    partial=bool(group['rates'] or any(x in plain(price+' '+person) for x in ['دلار','یورو','بلیط','بلیت','از ']))
    fare_known=bool(lines and len(lines)==1 and lines[0].charge_basis=='per_person' and
                    lines[0].components[0].amount_status=='known' and lines[0].components[0].currency_code=='IRR' and not partial and (plain(person)=='رایگان' or re.fullmatch(r'\d[\d,]*\s*(?:تومان|ریال)',plain(person))))
    extra=[]
    if group['additional_fare']:
        extra=[component('بلیط هواپیما؛ حدودی، خارج از نرخ جدول',group['additional_fare'], 'airfare',kind='airfare')]
        extra[0].included_in_displayed_total=False
        ev(extra[0].id,'amount_decimal',group['additional_fare'],'#tb_hotel #tb_desc',status='observed')
    additional_costs=review.get('additional_costs',[]) if review else []
    for i,cost in enumerate(additional_costs):
        extra.append(MoneyComponent(id=offerid+':additional:'+str(i),component_type='admission',
            amount_status='unpriced',mandatory=cost['mandatory'],included_in_displayed_total=False,
            charge_basis='per_person',conditions=cost['label'],source_ids=[sid]))
        ev(extra[-1].id,'conditions',cost['claim'],cost['selector'])
    # A published hotel-group base fare is meaningful without being a final
    # mixed-currency total. Scope qualification to labelled adult per-person rows.
    adult_rates=[r for r in rawrates if 'هر نفر' in plain(r['label']) and 'کودک' not in plain(r['label'])]
    published_base_fare=bool(group['complete'] and adult_rates and extra and
        extra[0].amount_status=='known' and 'حدود' in plain(group['additional_fare']) and
        all(re.fullmatch(r'\d[\d,]*\s*(?:دلار|یورو)\s*\+\s*(?:بلیط|بلیت) هواپیما',plain(r['value'])) for r in adult_rates))
    if additional_costs and fare_known:
        published_base_fare=True;fare_known=False;partial=True
    offer=Offer(id=offerid,tour_id=key,source_offer_id=d['source_id'],origin=origin,departure_scope='specified',departure_ids=[depid],
        accommodation_option_id=aid,transport_option_id=tid,price_kind='exact' if fare_known else 'indicative' if partial else 'unknown',
        price_completeness='complete' if fare_known else 'partial' if partial else 'unknown',price_lines=lines,price_components=extra,
        advertised_price_text=price or person or None,availability_status=status,availability_checked_at=at,price_observed_at=at,
        booking_url=raw.reference.source_url if d['booking']['enabled'] else None,booking_method='source_registration' if d['booking']['enabled'] else None,
        pricing_conditions=texts,policies=Policies(original_text=texts),extra_attributes={'booking_evidence':d['booking'],'additional_fare_kind':'indicative' if extra else None},**common)
    if review:
        for field in ('included_credit','price_basis_context'):
            if field in review:
                offer.extra_attributes[field]=review[field]
                ev(offerid,field,review[field],'.itinerary',status='derived',derivation=review['id'])
    reasons=[]
    checked=raw.payload.get('listing_at')
    if listing and checked and listing.get('id')==d['source_id']:
        ls=SourceObservation(id=key+':listing:'+content_hash(listing)[:16],agency_id='dalahoo',source_url=listing['listing_urls'][0],
            observed_at=checked,source_type='category_card',content_hash=content_hash(listing),raw_payload=listing)
        sources.append(ls)
        product.listing_checked_at=checked;product.current_listing_urls=listing['listing_urls']
        product.listing_visibility='visible'
        ev(key,'currently_offered',listing,'#moreInfo .trippack',source_id=ls.id,observed=checked)
    else:reasons.append('no_matching_primary_listing')
    if not fresh(at,now) or checked is not None and not fresh(checked,now):reasons.append('stale_or_unverified_capture')
    if not start or start.iso_date<now.date().isoformat() or (not stamp and start.iso_date==now.date().isoformat()) or (stamp and datetime.fromisoformat(stamp)<=now):reasons.append('no_future_departure')
    first=date_spec(program[0]['date']) if program else None
    if start and first and start.iso_date!=first.iso_date:reasons.append('conflicting_departure_date')
    if not d['booking']['enabled']:reasons.append('no_enabled_matching_registration')
    if status not in {'available','limited'}:reasons.append('nonpositive_capacity')
    if not origin:reasons.append('unknown_exact_origin')
    if not route_rule:reasons.append('needs_semantic_review')
    if review and review['conflicts']:reasons.extend('source_conflict_'+c for c in review['conflicts'])
    if mode=='unknown' and route_rule!='onsite-sadr-program-v1' and not no_transport:reasons.append('unknown_included_mode')
    if not daytrip and not aid and not vehicle_only_nights(glance):
        if review and review['stays'] and any(s['selector'].startswith('.tableres2') for s in d['sections']):
            reasons.append('needs_accommodation_review')
            product.extra_attributes['normalization_status']='needs_semantic_review'
        else:reasons.append('unqualified_accommodation')
    if not fare_known and not published_base_fare:reasons.append('incomplete_or_unqualified_price')
    if 'خدمات ویزا' in primary:reasons.append('service_not_tour')
    product.currently_offered=not reasons
    product.extra_attributes['qualification']=reasons
    offer.extra_attributes['qualification']=reasons
    if reasons:
        offer.quality_flags.append('pending_semantic_review' if any(r in reasons for r in ['needs_semantic_review','needs_accommodation_review']) else
            'excluded_by_source_page' if status in {'sold_out','expired'} or not d['booking']['enabled'] else 'incomplete_source_qualification')
    from .boarding import owned_boardings
    offers,departures,transport=owned_boardings(glance.get('محل حرکت',''),plain(movement),
                                              (product,[offer],[departure],transport),ev)
    return NormalizedTourBundle(agency=AGENCY,product=product,departures=departures,hotels=hotels,
        accommodation_options=accommodation,transport_options=transport,offers=offers,sources=sources,evidence=evidence)

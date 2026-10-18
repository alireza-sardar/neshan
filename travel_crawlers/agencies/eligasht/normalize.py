from datetime import datetime
import re
from travel_crawlers.catalog import content_hash
from travel_crawlers.domain import *
from .adapter import AGENCY as SPEC
AGENCY=AgencyIdentity(id='eligasht',slug='eligasht',name='Eligasht / الی گشت',website_url=SPEC.origin,names_by_language={'fa':'الی گشت'})
VERSION='eligasht-normalizer-4'
AIRPORTS={'THR':('تهران','IR'),'IKA':('تهران','IR'),'IST':('استانبول','TR'),'AYT':('آنتالیا','TR'),'ANK':('آنکارا','TR'),'DXB':('دبی','AE'),'KIH':('کیش','IR'),'MHD':('مشهد','IR')}
def clean(v): return re.sub(r'\s+',' ',str(v or '')).strip()
def loc(code):
 name,country=AIRPORTS.get(code,(code,None));return Location(name=name,city=name,country_code=country,code=code,code_system='IATA')
def iso(v): return DateSpec(original_text=v,original_calendar='gregorian',original_year=int(v[:4]),original_month=int(v[5:7]),original_day=int(v[8:10]),iso_date=v,precision='day',year_known=True)
def dt(day,value):
 value=clean(value)
 return f'{day}T{value}:00' if re.fullmatch(r'\d\d:\d\d',value) else None
def rooms_from(page):
 root=(page or {}).get('result') or page or {}; return ((root.get('rooms') or {}).get('items') or root.get('items') or [])
def normalize(raw):
 q=raw.payload['query']; data=raw.payload['result']; result=data.get('result') or {}; start,end=q['departureDate'],q['arrivalDate']; base=f'eligasht:{q["departure"]}:{q["arrival"]}:{start}:{end}'; sid=base+':api:'+content_hash(data)[:12]; common={'agency_id':'eligasht','source_ids':[sid],'observed_at':raw.observed_at,'extraction_version':VERSION}
 origin,dest=loc(q['departure']),loc(q['arrival']); nights=max(0,(datetime.fromisoformat(end)-datetime.fromisoformat(start)).days); family=f'eligasht:package-family:{q["departure"]}:{q["arrival"]}:{nights}'
 product=TourProduct(id=base,source_tour_id=base,title=f'تور {dest.name} از {origin.name}',canonical_url=f'https://www.eligasht.com/tours/{q["arrival"].lower()}',source_urls=[raw.reference.source_url],origin_options=[origin],destination_stops=[dest],route_order_known=True,duration=Duration(days=nights+1,nights=nights,original_text=f'{nights} شب'),publication_status='listed',listing_visibility='visible',currently_offered=False,listing_checked_at=raw.observed_at,current_listing_urls=[raw.reference.source_url],**common)
 depid=base+':departure'; dep=DepartureOption(id=depid,tour_id=base,source_departure_id=start,schedule_type='fixed',start=iso(start),end=iso(end),duration=product.duration,availability_status='available',**common)
 flights=[]; flight_ids={}; seat_counts={}
 for ix,(direction,key,day) in enumerate((('outbound','departureFlight',start),('inbound','arrivalFlight',end))):
  f=result.get(key) or {}; seg=f.get('segment') or {}; o=loc(seg.get('departureAirportCode') or q['departure']); d=loc(seg.get('arrivalAirportCode') or q['arrival']); fid=str(f.get('id') or '')
  flight_ids[direction]=fid;seat_counts[direction]=f.get('remainSeat')
  baggage={k:seg.get(k) for k in ('allowedBaggageWeight','allowedExtraBaggageWeight','allowedBaggageCount','allowedBaggageTitle') if seg.get(k) is not None}
  flights.append(TransportSegment(id=f'{base}:flight:{ix}',sequence=ix,direction=direction,mode='flight',origin=o,destination=d,departure_datetime=dt(day,seg.get('departureTime') or f.get('departureTime')),arrival_datetime=dt(day,seg.get('arrivalTime') or f.get('arrivalTime')),operator=clean(seg.get('airlineName') or f.get('airlineName')) or None,marketing_carrier=clean(seg.get('airlineCode') or f.get('airlineCode')) or None,operating_carrier=clean(seg.get('departureOperatingAirlineCode')) or None,service_number=clean(seg.get('flightNumber') or f.get('flightNumber')) or None,vehicle_type=clean(seg.get('airplaneName')) or None,baggage_allowance=baggage,original_text=clean(seg.get('flightTypeTitle') or f.get('flightTypeTitle')) or None))
 flight_pages=raw.payload.get('flight_pages') or {}
 trans=TransportOption(id=base+':transport',tour_id=base,segments=flights,included_in_package=True,extra_attributes={'selected_flight_seats':seat_counts,'selected_flight_ids':flight_ids,'cached_flight_alternative_count':len(flight_pages),'flight_options_status':'partial_source_site' if not flight_pages else 'partially_expanded'},**common)
 sources=[SourceObservation(id=sid,agency_id='eligasht',source_url=raw.reference.source_url,observed_at=raw.observed_at,source_type='api',content_hash=content_hash(data),raw_payload={'query':{k:v for k,v in q.items() if k!='searchKey'},'result':result})]
 evidence=[Evidence(id=base+':booking-cta',entity_id=base,field_path='booking.cta',source_id=sid,json_path='result.hotels.items[*].room.isOfflineReservation',raw_value={'required_api_fields':['room.price.amount','room.isOfflineReservation','room.reservationState'],'dom_contract':'enabled CTA observed for priced non-offline rows including remainRoom=0'},extraction_method='api_field+observed_dom_contract',confidence=.9,observed_at=raw.observed_at)]
 pages=raw.payload.get('pages'); page_iter=pages if pages is not None else [data]; room_pages=raw.payload.get('room_pages') or {}; hs=[];acc=[];offers=[]; rejected={'no_positive_flight_seats':0,'offline_reservation':0,'sold_out_reservation_state':0,'invalid_price':0,'missing_cached_rooms':0}; seats=all(isinstance(seat_counts[x],(int,float)) and seat_counts[x]>0 for x in seat_counts)
 for page in page_iter:
  for i,h in enumerate(((page.get('result') or {}).get('hotels') or {}).get('items') or []):
   hid_src=str(h.get('id') or i); rpage=room_pages.get(hid_src); room_rows=rooms_from(rpage) or [h.get('room') or {}]
   room_status='expanded' if rpage else 'partial_source_site'
   rating=h.get('rating');rating=rating if isinstance(rating,(int,float)) and rating>=0 else None; hotel_id=f'{base}:hotel:{hid_src}'
   hotel=Hotel(id=hotel_id,source_hotel_id=hid_src,name=clean(h.get('name')) or 'هتل نامشخص',location=Location(name=clean(h.get('city')) or None,city=clean(h.get('city')) or None,district=clean(h.get('location')) or None,address=clean(h.get('location')) or None),star_rating=rating,extra_attributes={'source_hotel_area':h.get('location')},**common);
   if not any(x.id==hotel_id for x in hs): hs.append(hotel)
   for ri,room in enumerate(room_rows):
    price=room.get('price') or h.get('price') or {}; amount=price.get('amount'); state=clean(room.get('reservationState')).casefold(); offline=room.get('isOfflineReservation') is True
    if not seats:rejected['no_positive_flight_seats']+=1;continue
    if offline:rejected['offline_reservation']+=1;continue
    if any(x in state for x in ('sold','unavailable','ناموجود','تکمیل')):rejected['sold_out_reservation_state']+=1;continue
    if not isinstance(amount,(int,float)) or not 0<amount<10**10:rejected['invalid_price']+=1;continue
    oid=f'{base}:offer:{hid_src}:{clean(room.get("roomId") or ri)}'; aid=f'{base}:acc:{hid_src}:{ri}'; stock=room.get('remainRoom'); currency='IRR' if price.get('currencyCode') in {'Toman','IRR'} else price.get('currencyCode');factor='10' if price.get('currencyCode')=='Toman' else '1'; exact=str(int(amount)*(10 if factor=='10' else 1)); adults=max(1,q.get('passengers',[{'adultCount':2}])[0].get('adultCount',2)); derived=str(int(exact)//adults)
    acc.append(AccommodationOption(id=aid,tour_id=base,selection_mode='fixed',stay_items=[StayItem(hotel_id=hotel_id,nights=nights,meal_plan=clean(room.get('boardTitle')) or None,room_options=[RoomOption(id=f'{aid}:room:{room.get("roomId") or ri}',name=clean(room.get('title')) or None)])],**common))
    fixed=MoneyComponent(id=oid+':total',component_type='package',amount_decimal=exact,currency_code=currency,original_amount_text=f'{amount} {price.get("currencyCode")}',original_unit=price.get('currencyCode'),canonical_unit_factor=factor,charge_basis='per_booking',mandatory=True,included_in_displayed_total=True,amount_status='known',source_ids=[sid])
    indicative=MoneyComponent(id=oid+':derived-component',component_type='package',amount_decimal=derived,currency_code=currency,original_amount_text=f'تقسیم مجموع {adults} مسافر',charge_basis='per_person',mandatory=True,included_in_displayed_total=True,amount_status='known',source_ids=[sid])
    lines=[PriceLine(id=oid+':party',offer_id=oid,charge_basis='per_booking',room_occupancy=adults,components=[fixed],original_label=f'مجموع {adults} مسافر',source_ids=[sid]),PriceLine(id=oid+':derived',offer_id=oid,traveler_category='adult',charge_basis='per_person',room_occupancy=adults,components=[indicative],original_label=f'سهم تقریبی هر نفر از مجموع {adults} مسافر',source_ids=[sid],quality_flags=['derived_from_fixed_party_total','not_traveler_rate'])]
    offers.append(Offer(id=oid,tour_id=base,source_offer_id=f'{hid_src}:{room.get("roomId")}',origin=origin,departure_scope='specified',departure_ids=[depid],accommodation_option_id=aid,transport_option_id=trans.id,price_kind='indicative',price_completeness='partial',price_lines=lines,advertised_price_text=fixed.original_amount_text,availability_status='available',capacity=stock if isinstance(stock,int) and stock>0 else None,availability_checked_at=raw.observed_at,price_observed_at=raw.observed_at,booking_url=raw.reference.source_url,booking_method='source_online_booking',requires_confirmation=True,pricing_conditions='مجموع ثابت دو مسافر؛ سهم هر نفر تقریبی و قیمت لحظه‌ای است',extra_attributes={'room_stock':stock,'room_stock_status':'counted' if isinstance(stock,int) and stock>0 else 'unknown_confirm_on_source','room_stock_label':f'{stock} اتاق باقی مانده' if isinstance(stock,int) and stock>0 else 'تعداد اتاق اعلام نشده — موجودی در سایت تأیید شود','cached_party':q.get('passengers',[]),'room_options_status':room_status,'room_options_note':None if rpage else 'سایر اتاق‌ها در سایت','booking_cta_contract':'انتخاب اتاق و ادامه رزرو: enabled for priced non-offline row'},**common))
 product.currently_offered=bool(offers);product.extra_attributes={'qualification':[] if offers else ['no_bookable_price_and_flight_evidence'],'rejected_row_counts':{k:v for k,v in rejected.items() if v},'card_family_id':family,'card_family_title':f'تور {dest.name} از {origin.name} · {nights} شب','card_family_axes':['date','hotel','room','flight','price'],'source_query':{k:v for k,v in q.items() if k!='searchKey'}}

 return NormalizedTourBundle(agency=AGENCY,product=product,departures=[dep],hotels=hs,accommodation_options=acc,transport_options=[trans],offers=offers,sources=sources,evidence=evidence)

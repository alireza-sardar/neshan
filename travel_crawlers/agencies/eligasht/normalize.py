from datetime import datetime,timezone
from travel_crawlers.catalog import content_hash
from travel_crawlers.domain import *
from .adapter import AGENCY as SPEC
AGENCY=AgencyIdentity(id='eligasht',slug='eligasht',name='Eligasht / الی گشت',website_url=SPEC.origin,names_by_language={'fa':'الی گشت'})
VERSION='eligasht-normalizer-3'
AIRPORTS={'THR':('تهران','IR'),'IKA':('تهران','IR'),'IST':('استانبول','TR'),'AYT':('آنتالیا','TR'),'ANK':('آنکارا','TR'),'DXB':('دبی','AE'),'KIH':('کیش','IR'),'MHD':('مشهد','IR')}
def loc(code):
 name,country=AIRPORTS.get(code,(code,None));return Location(name=name,city=name,country_code=country,code=code,code_system='IATA')
def iso(v): return DateSpec(original_text=v,original_calendar='gregorian',original_year=int(v[:4]),original_month=int(v[5:7]),original_day=int(v[8:10]),iso_date=v,precision='day',year_known=True)
def normalize(raw):
 q=raw.payload['query']; data=raw.payload['result']; result=data.get('result') or {}; hotels=(result.get('hotels') or {}).get('items') or []
 start,end=q['departureDate'],q['arrivalDate']; base='eligasht:'+q['departure']+':'+q['arrival']+':'+start+':'+end
 sid=base+':api:'+content_hash(data)[:12]; common={'agency_id':'eligasht','source_ids':[sid],'observed_at':raw.observed_at,'extraction_version':VERSION}
 origin,dest=loc(q['departure']),loc(q['arrival']); nights=max(0,(datetime.fromisoformat(end)-datetime.fromisoformat(start)).days)
 family=f'eligasht:package-family:{q["departure"]}:{q["arrival"]}:{nights}'
 product=TourProduct(id=base,source_tour_id=base,title=f'تور {dest.name} از {origin.name}',canonical_url=f'https://www.eligasht.com/tours/{q["arrival"].lower()}',source_urls=[raw.reference.source_url],origin_options=[origin],destination_stops=[dest],route_order_known=True,duration=Duration(days=nights+1,nights=nights,original_text=f'{nights} شب'),publication_status='listed',listing_visibility='visible',currently_offered=False,listing_checked_at=raw.observed_at,current_listing_urls=[raw.reference.source_url],**common)
 depid=base+':departure'; dep=DepartureOption(id=depid,tour_id=base,source_departure_id=start,schedule_type='fixed',start=iso(start),end=iso(end),duration=product.duration,availability_status='available',**common)
 flight=[]
 for ix,(direction,key) in enumerate((('outbound','departureFlight'),('inbound','arrivalFlight'))):
  f=result.get(key) or {}; segment=f.get('segment') or {}
  o=loc(segment.get('departureAirportCode') or f.get('departureAirportCode') or q['departure']); d=loc(segment.get('arrivalAirportCode') or f.get('arrivalAirportCode') or q['arrival'])
  airline=segment.get('airlineName') or f.get('airlineName'); number=segment.get('flightNumber') or f.get('flightNumber')
  flight.append(TransportSegment(id=f'{base}:flight:{ix}',sequence=ix,direction=direction,mode='flight',origin=o,destination=d,operator=airline,service_number=str(number) if number else None,original_text=airline))
 seat_counts={direction: (result.get(key) or {}).get('remainSeat') for direction,key in
              (('outbound','departureFlight'),('inbound','arrivalFlight'))}
 trans=TransportOption(id=base+':transport',tour_id=base,segments=flight,included_in_package=True,
                       extra_attributes={'selected_flight_seats': seat_counts},**common)
 evidence=[Evidence(id=base+':availability', entity_id=base, field_path='availability.flight_seats', source_id=sid, json_path='result.departureFlight.remainSeat', raw_value=[(result.get(k) or {}).get('remainSeat') for k in ('departureFlight','arrivalFlight')], extraction_method='api_field', confidence=1.0, observed_at=raw.observed_at)]
 sources=[SourceObservation(id=sid,agency_id='eligasht',source_url=raw.reference.source_url,observed_at=raw.observed_at,source_type='api',content_hash=content_hash(data),raw_payload={'query':q,'result':result})]
 hs=[]; acc=[]; offers=[]; rejected={'no_positive_flight_seats': 0, 'offline_reservation': 0, 'sold_out_reservation_state': 0, 'invalid_price': 0}
 seats=all(isinstance((result.get(k) or {}).get('remainSeat'), (int, float)) and (result.get(k) or {}).get('remainSeat') > 0 for k in ('departureFlight','arrivalFlight'))
 for i,h in enumerate(hotels):
  room=h.get('room') or {}; price=room.get('price') or h.get('price') or {}; amount=price.get('amount'); stock=room.get('remainRoom')
  state=str(room.get('reservationState') or '').casefold()
  explicit_sold = room.get('isOfflineReservation') is True or any(x in state for x in ('sold', 'unavailable', 'ناموجود', 'تکمیل'))
  # A zero count is source-unknown inventory: the observed page still enables
  # its priced room-selection CTA. Only explicit sold-out evidence rejects it.
  if not seats:
   rejected['no_positive_flight_seats'] += 1; continue
  if room.get('isOfflineReservation') is True:
   rejected['offline_reservation'] += 1; continue
  if any(x in state for x in ('sold', 'unavailable', 'ناموجود', 'تکمیل')):
   rejected['sold_out_reservation_state'] += 1; continue
  if not (isinstance(amount,(int,float)) and 0<amount<10**10):
   rejected['invalid_price'] += 1; continue
  hid=f'{base}:hotel:{h.get("id",i)}'; aid=f'{base}:acc:{i}'; oid=f'{base}:offer:{i}'
  rating=h.get('rating'); rating = rating if isinstance(rating, (int, float)) and rating >= 0 else None
  hotel=Hotel(id=hid,source_hotel_id=str(h.get('id')),name=h.get('name') or 'هتل نامشخص',location=Location(name=h.get('city'),city=h.get('city')) if h.get('city') else None,star_rating=rating,**common);hs.append(hotel)
  acc.append(AccommodationOption(id=aid,tour_id=base,selection_mode='fixed',stay_items=[StayItem(hotel_id=hid,nights=nights,meal_plan=room.get('boardTitle'))],**common))
  code='IRR' if price.get('currencyCode') in {'Toman','IRR'} else price.get('currencyCode'); factor='10' if price.get('currencyCode')=='Toman' else '1'; per=str(int(amount)//max(1,q.get('passengers',[{'adultCount':1}])[0].get('adultCount',1))*(10 if factor=='10' else 1))
  comp=MoneyComponent(id=oid+':price',component_type='package',amount_decimal=per,currency_code=code,original_amount_text=str(amount)+' '+str(price.get('currencyCode')),original_unit=price.get('currencyCode'),canonical_unit_factor=factor,charge_basis='per_person',mandatory=True,included_in_displayed_total=True,amount_status='known',source_ids=[sid])
  line=PriceLine(id=oid+':line',offer_id=oid,traveler_category='adult',room_occupancy=q['passengers'][0].get('adultCount'),charge_basis='per_person',components=[comp],original_label=room.get('title'),source_ids=[sid])
  offers.append(Offer(id=oid,tour_id=base,source_offer_id=f'{h.get("id")}:{room.get("roomId")}',origin=origin,departure_scope='specified',departure_ids=[depid],accommodation_option_id=aid,transport_option_id=trans.id,price_kind='from',price_completeness='partial',price_lines=[line],advertised_price_text=comp.original_amount_text,availability_status='available',capacity=stock if isinstance(stock, int) and stock > 0 else None,availability_checked_at=raw.observed_at,price_observed_at=raw.observed_at,booking_url=raw.reference.source_url,booking_method='source_online_booking',requires_confirmation=True,pricing_conditions='قیمت لحظه‌ای هر نفر — قابل تغییر', extra_attributes={'room_stock': stock, 'room_stock_status': 'counted' if isinstance(stock, int) and stock > 0 else 'unknown_confirm_on_source', 'room_stock_label': (f'{stock} اتاق باقی مانده' if isinstance(stock, int) and stock > 0 else 'تعداد اتاق اعلام نشده — موجودی در سایت تأیید شود'), 'cached_party': q.get('passengers', [])}, **common))
 product.currently_offered=bool(offers)
 product.extra_attributes={'qualification':[] if offers else ['no_bookable_price_and_flight_evidence'],
  'rejected_row_counts': {reason: count for reason, count in rejected.items() if count},
  # The family is the source-owned route plus stay length. Today each source
  # window remains an independently normalized product; the shared family-card
  # projection can join its date × hotel × room × flight offers without mixing.
  'card_family_id': family, 'card_family_title': f'تور {dest.name} از {origin.name} · {nights} شب',
  'card_family_axes': ['date', 'hotel', 'price'],
  'source_query':{k:v for k,v in q.items() if k!='searchKey'}}
 return NormalizedTourBundle(agency=AGENCY,product=product,departures=[dep],hotels=hs,accommodation_options=acc,transport_options=[trans],offers=offers,sources=sources,evidence=evidence)

"""Date/party-specific source package observations; no booking operations."""

import asyncio
import copy
import hashlib
import json
import os
import sqlite3
import time
import aiohttp
from collections import Counter, OrderedDict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from travel_crawlers.domain import Location, MoneyComponent, Offer, QuoteRequest, QuoteResult
from travel_crawlers.normalization import stable_id, text_key
from travel_crawlers.core.serialization import utc
from .availability import AVAILABILITY_MODE, availability_basis
from .config import DEFAULT_DB, SLUG
from .http import PublicHTTP, SourceError

TTL = 120


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def configurations(path, tour_id):
    """Resolve IDs using the same source keys as discovery, without loading bundles."""
    if not Path(path).exists(): return []
    db = sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)
    db.row_factory = sqlite3.Row
    try:
        result = []
        for row in db.execute('''SELECT c.*,s.observed_at,s.evidence_json,i.data_json
            FROM tour_listing_catalog c JOIN tour_category_items i ON i.item_key=c.item_key
            JOIN tour_category_seeds s ON s.url=i.seed_url
            WHERE s.status='complete' AND s.in_current_sitemap=1 AND i.excluded_by_page=0'''):
            if tour_id not in {stable_id(SLUG,'tour',row['item_key']),stable_id(SLUG,'tour',row['item_url']) if row['item_url'] else ''}:
                continue
            try:
                age = (datetime.now(timezone.utc)-datetime.fromisoformat(row['observed_at'])).total_seconds()
                evidence, card, config = json.loads(row['evidence_json']), json.loads(row['data_json']), json.loads(row['search_config_json'])
                if not 0 <= age <= 86400 or evidence.get('mode') != AVAILABILITY_MODE or not availability_basis(card): continue
                if config.get('tour-package-search') != '1' or not config.get('origin-code') or not config.get('dest-code'): continue
                if config not in result: result.append(config)
            except (ValueError,TypeError): continue
        return result
    except sqlite3.Error:
        return []
    finally: db.close()


def config_location(config, prefix):
    return Location(code=config.get(prefix+'-code'), code_system='IATA',
        name=config.get(prefix+'-city-fa') or config.get(prefix+'-city-en'),
        city=config.get(prefix+'-city-en'), country_code=config.get(prefix+'-country-code'),
        aliases=[v for k in ('-title','-city-fa','-city-en','-code') if (v:=config.get(prefix+k))],
        names_by_language={lang:config[prefix+'-city-'+lang] for lang in ['fa','en'] if config.get(prefix+'-city-'+lang)})


def select_config(values, request):
    if request.origin:
        if request.origin.code_system not in {None,'IATA'}:
            raise SourceError('unsupported_origin_code_system')
        queries = {text_key(x) for x in [request.origin.code,request.origin.name,request.origin.city] if x}
        values = [c for c in values if queries and queries.issubset({text_key(v) for v in config_location(c,'origin').aliases})
                  and (not request.origin.country_code or request.origin.country_code==c.get('origin-country-code'))]
    if len(values) != 1: raise SourceError('unsupported_or_ambiguous_source_configuration')
    return values[0]


def party_rooms(request):
    people = request.party.travelers
    if len(people) > 9 or any(t.category not in {'adult','child','infant'} for t in people):
        raise SourceError('unsupported_party')
    for t in people:
        if t.price_line_id or t.bed_requirement != 'unknown':
            raise SourceError('unsupported_traveler_price_or_bed_selection')
        if t.category == 'adult' and t.age is not None and t.age < 12:
            raise SourceError('unsupported_adult_age')
        if t.category != 'adult' and (t.age is None or not float(t.age).is_integer() or not 1 <= t.age <= 11
                or (t.category=='infant') != (t.age <= 2)):
            raise SourceError('unsupported_child_age_category')
    groups = request.party.rooms or [{'traveler_ids':[t.id for t in people]}]
    if not 1 <= len(groups) <= 3: raise SourceError('unsupported_room_count')
    all_ids, rooms = [], []
    by_id = {t.id:t for t in people}
    for group in groups:
        if set(group) != {'traveler_ids'} or not isinstance(group['traveler_ids'],list):
            raise SourceError('explicit_room_allocation_required')
        ids = group['traveler_ids'];all_ids.extend(ids)
        if any(i not in by_id for i in ids): raise SourceError('invalid_room_traveler')
        adults = sum(by_id[i].category=='adult' for i in ids)
        ages = [int(by_id[i].age) for i in ids if by_id[i].category!='adult']
        if not 1 <= adults <= 4 or len(ages)>3: raise SourceError('unsupported_room_occupancy')
        rooms.append({'adults':adults,**({'childAges':ages} if ages else {})})
    if Counter(all_ids) != Counter(by_id.keys()): raise SourceError('invalid_room_allocation')
    if request.party.room_occupancy is not None and (len(rooms)!=1 or len(people)!=request.party.room_occupancy):
        raise SourceError('room_occupancy_mismatch')
    return rooms


def payload(config, request):
    if not request.start_date or not request.end_date:
        raise SourceError('explicit_dates_required')
    start,end = date.fromisoformat(request.start_date),date.fromisoformat(request.end_date)
    if start <= datetime.now(timezone.utc).date() or not 1 <= (end-start).days <= 30 or (start-datetime.now(timezone.utc).date()).days > 365:
        raise SourceError('unsupported_date_range')
    if request.nights is not None and request.nights != (end-start).days:
        raise SourceError('nights_date_mismatch')
    if request.variant_id or request.residency or request.nationality not in {None,'IR'} or request.requested_currency not in {None,'IRR'}:
        raise SourceError('unsupported_quote_options')
    rooms = party_rooms(request)
    tags = [int(t) for t in config.get('tag-ids','').split(',') if t.strip().isdigit()]
    if config.get('tag-ids') and len(tags) != len([t for t in config['tag-ids'].split(',') if t.strip()]):
        raise SourceError('source_tag_drift')
    routes = []
    for d,from_,to in [(request.start_date,'origin','dest'),(request.end_date,'dest','origin')]:
        routes.append({'departureDate':d,'origin':config[from_+'-code'],'destination':config[to+'-code'],
            'originMultiAirport':config.get(from_+'-text','').split('|')[-1]=='is_all',
            'destinationMultiAirport':config.get(to+'-text','').split('|')[-1]=='is_all'})
    air = {'cabinPref':['Economy'],'originDestinationInformation':routes,
           'travelers':[{'code':code,'quantity':sum(t.category==kind for t in request.party.travelers)} for kind,code in [('adult','ADT'),('child','CHD'),('infant','INF')]]}
    if not tags: air['searchConfig']={'type':'Sync','reducedDataIndicator':True}
    hotel = {'startDate':request.start_date,'endDate':request.end_date,
             'city':{'name':config.get('dest-city-en'),'country':config.get('dest-country-code')},
             'rateRange':{'minRate':1,'maxRate':5},'currency':'IRR','nationality':'IR','roomStayCandidates':rooms}
    if not hotel['city']['name'] or not hotel['city']['country']: raise SourceError('source_city_drift')
    return {**({'searchConfig':{'type':'Sync','reducedDataIndicator':True,'applyTagFilter':True,'tagIds':tags}} if tags else {}),
            'airLowFareSearchRQ':air,'hotelAvailRQ':hotel}


def money(raw, key):
    if not isinstance(raw,dict) or raw.get(key) is None or raw.get('currency') not in {'IRR','USD','EUR'}: return None
    try:
        amount = Decimal(str(raw[key]))
        if not amount.is_finite() or amount < 0: return None
        return {'amount':format(amount,'f'),'currency':raw['currency'],'source_field':key}
    except InvalidOperation: return None


def named(values):
    if not isinstance(values,list): return ''
    return next((x.get('name') for lang in ['fa','en'] for x in values if isinstance(x,dict) and x.get('language','').lower()==lang), '')


def airport(raw):
    return {'code':raw.get('code'),'name':named(raw.get('airportNames')), 'city':named(raw.get('cityNames'))}


def endpoint_matches(raw, config, prefix):
    if raw.get('code') == config.get(prefix+'-code'): return True
    if config.get(prefix+'-text','').split('|')[-1] != 'is_all': return False
    cities = {text_key(x.get('name')) for x in raw.get('cityNames',[]) if isinstance(x,dict)}
    return bool(cities & {text_key(config.get(prefix+'-city-fa')),text_key(config.get(prefix+'-city-en'))} - {''})


def flights(raw, config, request):
    if not isinstance(raw,dict) or not isinstance(raw.get('pricedItineraries'),list): raise SourceError('flight_schema_drift')
    expected = set(config.get('expected-airline-codes','').split(','))- {''}
    result = []
    for value in raw['pricedItineraries']:
        options = value.get('originDestinationOptions',[])
        if len(options)!=2: continue
        segments, codes, matched = [], set(), True
        for i,opt in enumerate(options):
            legs = opt.get('flightSegments',[])
            if not legs: matched=False;break
            from_,to,day = ('origin','dest',request.start_date) if i==0 else ('dest','origin',request.end_date)
            if (not endpoint_matches(legs[0].get('departureAirport',{}),config,from_) or
                    not endpoint_matches(legs[-1].get('arrivalAirport',{}),config,to) or
                    str(legs[0].get('departureDateTime',''))[:10] != day): matched=False;break
            for leg in legs:
                airline = leg.get('airline',{}).get('operating',{})
                code = airline.get('code');codes.add(code)
                rbd = leg.get('rbd',{})
                if rbd.get('statusCode') not in {None,'A'} or (rbd.get('quantity') is not None and rbd['quantity'] < sum(t.category!='infant' for t in request.party.travelers)):
                    matched=False;break
                segments.append({'direction':'outbound' if i==0 else 'inbound','origin':airport(leg.get('departureAirport',{})),
                    'destination':airport(leg.get('arrivalAirport',{})),'departure':leg.get('departureDateTime'), 'arrival':leg.get('arrivalDateTime'),
                    'airline_code':code,'airline_name':named(airline.get('names')),'flight_number':leg.get('flightNumber'),
                    'baggage':[{'category':b.get('passengerTypeCode'),'amount':str(b['amount']) if isinstance(b.get('amount'),Decimal) else b.get('amount'),'unit':b.get('unit')} for b in leg.get('freeBaggage',[])]})
        if not matched or expected and (not codes or not codes.issubset(expected)): continue
        fare = value.get('pricingInfo',{}).get('itinTotalFare',{})
        equiv,total = money(fare.get('equivFare'),'amount'),money(fare.get('totalFare'),'amount')
        item = {'segments':segments,'price':equiv or total,'equiv_fare':equiv,'total_fare':total,
                'price_basis':'whole_party_round_trip','airline_constraint_match':True,
                'passenger_fares':[{'category':f.get('passengerTypeCode'),'price':money(f.get('totalFare'),'amount'),'price_basis':'per_passenger_round_trip'} for f in value.get('pricingInfo',{}).get('passengerFares',[])]}
        item['id'] = stable_id(SLUG,'live-flight',digest(item));result.append(item)
    return result


def hotels(raw, config):
    if not isinstance(raw,dict) or not isinstance(raw.get('hotelStays'),list): raise SourceError('hotel_schema_drift')
    values = raw['hotelStays']
    requested = set(str(x).strip() for x in config.get('tag-ids','').split(','))- {''}
    tagged = any(x.get('tags') or x.get('tagIds') for x in values)
    selected = []
    for h in values:
        if h.get('status') != 'OPEN': continue
        tags = h.get('tags') or h.get('tagIds') or []
        tags = {str(t.get('id') if isinstance(t,dict) else t) for t in tags}
        if requested and tagged and not requested & tags: continue
        info = h.get('basicPropertyInfo',{})
        if not info.get('hotelCode') or not info.get('hotelName'): continue
        selected.append((h,{'id':stable_id(SLUG,'live-hotel',str(info['hotelCode'])), 'name':info['hotelName'],
            'name_fa':next((n.get('hotelName') for n in info.get('otherHotelNames',[]) if n.get('lang','').lower()=='fa'),None),
            'stars':str(info['rate']) if isinstance(info.get('rate'),Decimal) else info.get('rate'), 'starting_price':money(h.get('minPrice'),'finalAmount') or money(h.get('minPrice'),'amountAfterTax'),
            'price_basis':'whole_room_party_all_nights_starting_price','constraint_match':not requested or tagged}))
    return selected


class LiveQuotes:
    def __init__(self, archive_db=DEFAULT_DB, *, client=None, clock=time.time, persist=True):
        self.archive_db = Path(archive_db)
        self.client, self.owns_client = client, client is None
        self.clock, self.persist = clock, persist
        self.cache, self.pending = OrderedDict(), {}
        self.start_lock = asyncio.Lock()
        self.expiry_timer = None

    def _expire_cache(self):
        for key,(expiry,_) in list(self.cache.items()):
            if expiry <= self.clock(): self.cache.pop(key,None)
        self._schedule_expiry()

    def _schedule_expiry(self):
        if self.expiry_timer: self.expiry_timer.cancel()
        self.expiry_timer = None
        if self.cache:
            delay = max(.01,min(v[0] for v in self.cache.values())-self.clock())
            self.expiry_timer = asyncio.get_running_loop().call_later(delay,self._expire_cache)

    def describe(self, tour_id):
        values = configurations(self.archive_db,tour_id)
        return {'supported':bool(values),'origins':[config_location(c,'origin').model_dump(mode='json',exclude_none=True) for c in values],
                'max_rooms':3,'max_travelers':9,'currency':'IRR','nationality':'IR','cabin':'Economy',
                'reason':None if values else 'no_current_online_source_configuration'}

    async def close(self):
        if self.expiry_timer: self.expiry_timer.cancel();self.expiry_timer=None
        for task in self.pending.values(): task.cancel()
        await asyncio.gather(*list(self.pending.values()),return_exceptions=True)
        self.pending.clear();self.cache.clear()
        if self.client and self.owns_client:
            await self.client.__aexit__(None,None,None);self.client=None

    async def quote(self, request):
        request = QuoteRequest.model_validate(request)
        fingerprint = digest(request.model_dump(mode='json'))
        def error(reason,status='unsupported'):
            return {'quote':QuoteResult(status=status,request=request,request_fingerprint=fingerprint,errors=[reason]).model_dump(mode='json'),
                    'hotels':[],'flights':[],'cached':False}
        if request.agency_id != SLUG: return error('wrong_agency')
        try:
            config = select_config(configurations(self.archive_db,request.tour_id),request)
            query = payload(config,request)
        except SourceError as exc: return error(str(exc))
        key = digest({'request':request.model_dump(mode='json'),'config':config})
        cached = self.cache.get(key)
        if cached and cached[0] > self.clock():
            self.cache.move_to_end(key)
            return {**copy.deepcopy(cached[1]),'cached':True}
        if key not in self.pending:
            if len(self.pending)>=2: return error('quote_service_busy','failed')
            self.pending[key] = asyncio.create_task(self._bounded(request,config,query,fingerprint,key))
        return copy.deepcopy(await asyncio.shield(self.pending[key]))

    async def _bounded(self, request, config, query, fingerprint, key):
        try:
            try:
                result = await asyncio.wait_for(self._collect(request,config,query,fingerprint),timeout=150)
            except (SourceError,TimeoutError,OSError,ValueError,KeyError,TypeError,aiohttp.ClientError) as exc:
                reason = str(exc) if isinstance(exc,SourceError) else type(exc).__name__
                result = {'quote':QuoteResult(status='failed',request=request,request_fingerprint=fingerprint,observed_at=utc(),errors=[reason]).model_dump(mode='json'),
                          'hotels':[],'flights':[],'cached':False}
            if result['quote']['status'] in {'success','partial','unavailable'}:
                if len(json.dumps(result,ensure_ascii=False).encode()) > 512000:
                    return {'quote':QuoteResult(status='failed',request=request,request_fingerprint=fingerprint,errors=['quote_output_limit']).model_dump(mode='json'),'hotels':[],'flights':[],'cached':False}
                # Do not extend the source observation's expiry on a cache hit.
                expiry = datetime.fromisoformat(result['quote']['expires_at']).timestamp()
                self.cache[key] = (expiry,result)
                while len(self.cache)>32: self.cache.popitem(last=False)
                self._schedule_expiry()
                if self.persist:
                    try: self._save(result)
                    except (OSError,sqlite3.Error): pass  # Observation caching is optional, not inventory.
            return result
        finally: self.pending.pop(key,None)

    def _save(self, result):
        path = self.archive_db.parent/'live-quotes.sqlite3'
        path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        db = sqlite3.connect(path)
        os.chmod(path,0o600)
        try:
            with db:
                db.execute('CREATE TABLE IF NOT EXISTS observations(id TEXT PRIMARY KEY,fingerprint TEXT,observed_at TEXT,expires_at TEXT,result_json TEXT)')
                q = result['quote']
                db.execute('INSERT OR REPLACE INTO observations VALUES(?,?,?,?,?)',(q['quote_id'],q['request_fingerprint'],q['observed_at'],q['expires_at'],json.dumps(result,ensure_ascii=False)))
                db.execute('DELETE FROM observations WHERE id NOT IN (SELECT id FROM observations ORDER BY observed_at DESC LIMIT 256)')
        finally: db.close()

    async def _collect(self, request, config, query, fingerprint):
        async with self.start_lock:
            if self.client is None:
                self.client = await PublicHTTP(workers=2,max_requests=1000000).__aenter__()
        raw = await self.client.post_json('/api/rest/airhotelsearch',query)
        observed = utc()
        expires = (datetime.fromisoformat(observed)+timedelta(seconds=TTL)).isoformat()
        flight_values = flights(raw.get('airLowFareSearchRS'),config,request)
        hotel_values = hotels(raw.get('hotelAvailRS'),config)
        # Public choices are compact; opaque hotelCodeContext only lives in this call.
        output = {'flights':flight_values[:20],'hotels':[h[1] for h in hotel_values[:50]],
                  'cached':False,'truncated':len(flight_values)>20 or len(hotel_values)>50,
                  'source_counts':{'matching_flights':len(flight_values),'matching_hotels':len(hotel_values)},
                  'selected_flight_id':None,'selected_hotel_id':None}
        quote = QuoteResult(status='unavailable',request=request,request_fingerprint=fingerprint,
            quote_id=stable_id(SLUG,'quote',fingerprint,observed),observed_at=observed,expires_at=expires)
        if not flight_values or not hotel_values:
            quote.errors = ['no_matching_flights' if not flight_values else 'no_matching_hotels']
            output['quote']=quote.model_dump(mode='json');return output
        flight = next((f for f in flight_values if f['id']==request.transport_option_id),None) if request.transport_option_id else flight_values[0]
        hotel = next((h for h in hotel_values if h[1]['id']==request.accommodation_option_id),None) if request.accommodation_option_id else hotel_values[0]
        if not flight or not hotel:
            quote.errors=['selected_choice_changed_or_unavailable']
            output['quote']=quote.model_dump(mode='json');return output
        output.update(selected_flight_id=flight['id'],selected_hotel_id=hotel[1]['id'])
        original, public = hotel
        context = original.get('hotelCodeContext') or original.get('basicPropertyInfo',{}).get('hotelCodeContext')
        if not context: raise SourceError('room_context_missing')
        room_query = {**query['hotelAvailRQ'],'plusFlight':True,
                      'hotelCodes':[{'hotelCode':original['basicPropertyInfo']['hotelCode'],'hotelCodeContext':context}]}
        room_raw = await self.client.post_json('/api/rest/hotelrooms',room_query)
        stays = room_raw.get('hotelStays')
        if not isinstance(stays,list): raise SourceError('room_schema_drift')
        if not stays:
            quote.errors=['no_rooms_for_selected_hotel'];output['quote']=quote.model_dump(mode='json');return output
        offer_count = 0
        for stay in stays:
            if str(stay.get('basicPropertyInfo',{}).get('hotelCode')) != str(original['basicPropertyInfo']['hotelCode']):
                raise SourceError('room_hotel_mismatch')
            if stay.get('status') != 'OPEN': continue
            rooms = stay.get('roomStays')
            if not isinstance(rooms,list): raise SourceError('room_schema_drift')
            types = {r.get('roomTypeCode'):r for r in stay.get('roomTypes',[])}
            for i,room in enumerate(rooms[:30]):
                if offer_count >= 30:
                    output['truncated']=True;break
                offer_count += 1
                i = offer_count
                room_price = money(room.get('totalPrice'),'finalAmount') or money(room.get('totalPrice'),'amountAfterTax')
                components = []
                for kind,p in [('flight',flight['price']),('hotel',room_price)]:
                    components.append(MoneyComponent(id=stable_id(SLUG,'quote-component',fingerprint,public['id'],i,kind),component_type=kind,
                        amount_decimal=p['amount'] if p else None,currency_code=p['currency'] if p else None,
                        amount_status='known' if p else 'unpriced',charge_basis='per_booking',
                        original_unit=p['currency'] if p else None,tax_status='source_total',
                        conditions='whole party round trip' if kind=='flight' else 'all selected rooms and all selected nights'))
                facts = []
                codes = room.get('roomTypeCodes',[])
                for code in codes:
                    info = types.get(code,{})
                    facts.append({'name':next((t.get('title') for t in info.get('roomTitles',[]) if t.get('title')),None),'meal_plan':info.get('mealPlanCode')})
                complete = all(p.amount_status=='known' for p in components) and bool(public['constraint_match']) and len(codes)==len(query['hotelAvailRQ']['roomStayCandidates']) and all(c in types for c in codes)
                offer = Offer(id=stable_id(SLUG,'live-offer',fingerprint,public['id'],i,observed),agency_id=SLUG,tour_id=request.tour_id,
                    origin=config_location(config,'origin'),accommodation_option_id=public['id'],transport_option_id=flight['id'],
                    price_kind='exact' if complete else 'indicative',price_completeness='complete' if complete else 'partial',
                    price_components=components,availability_status='available' if complete else 'unknown',
                    availability_checked_at=observed,price_observed_at=observed,valid_until=expires,
                    requires_confirmation=True,pricing_conditions='Source flight + room display; revalidation and agency confirmation required',
                    extra_attributes={'live':{'hotel':public,'rooms':facts,'room_price':room_price,'flight':flight,
                        'rooms_count':len(query['hotelAvailRQ']['roomStayCandidates']),'nights':(date.fromisoformat(request.end_date)-date.fromisoformat(request.start_date)).days,
                        'source_display_total':{c:format(sum(Decimal(p.amount_decimal) for p in components if p.currency_code==c),'f') for c in {p.currency_code for p in components}} if all(p.amount_status=='known' for p in components) else {}}})
                quote.offers.append(offer)
            if len(rooms)>30: output['truncated']=True
        if quote.offers:
            quote.status = 'partial' if output['truncated'] or any(o.price_completeness!='complete' for o in quote.offers) else 'success'
            quote.availability = 'available' if any(o.availability_status=='available' for o in quote.offers) else 'unknown'
            if not public['constraint_match']: quote.errors.append('hotel_tag_association_unverified')
        else: quote.errors=['no_rooms_for_selected_hotel']
        output['quote']=quote.model_dump(mode='json')
        return output

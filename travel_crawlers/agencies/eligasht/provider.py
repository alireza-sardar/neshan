"""Bounded, source-shaped Eligasht dynamic-package collector."""
import hashlib
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from travel_crawlers.base import BaseTravelCrawler
from travel_crawlers.core.paths import agency_data_dir
from travel_crawlers.core.serialization import utc
from travel_crawlers.domain import CrawlerCapabilities, RawTourObservation, TourReference

from .http import Client, SourceError
from .normalize import AGENCY, VERSION, normalize
from .store import Store

# These route codes are source-owned landing-page query values observed during
# qualification.  They are seeds, not inferred geography.
ROUTES = {
    'istanbul': ('THR', 'IST'),
    'antalya': ('THR', 'AYT'),
    'dubai': ('THR', 'DXB'),
    'kish': ('THR', 'KIH'),
    'mashhad': ('THR', 'MHD'),
}
NIGHTS = (3, 4, 5, 6, 7)
HORIZON_DAYS = 30
SHARDS = 4
PAGE_SIZE = 500
MAX_ROOM_EXPANSIONS_PER_WINDOW = 40
MAX_ROOM_EXPANSIONS_PER_RUN = 320
MAX_FLIGHT_EXPANSIONS_PER_WINDOW = 10
MAX_FLIGHT_EXPANSIONS_PER_RUN = 80


def window_key(q):
    return ':'.join((q['departure'], q['arrival'], q['departureDate'],
                     q['arrivalDate'], str(q['filters']['pagination']['pageIndex'])))


def route_for(url):
    parts = urlsplit(url)
    slug = parts.path.rstrip('/').split('/')[-1]
    if parts.scheme != 'https' or parts.netloc != 'www.eligasht.com' or slug not in ROUTES:
        raise ValueError('unsupported_or_unobserved_route_seed')
    return slug, ROUTES[slug]


def planned_windows(today=None, shard=None):
    """Return this six-hour shard's source query windows.

    Eligasht publishes dynamic packages only through search responses.  The
    collection scope (3--7 nights for each next-30-day check-in) is explicit;
    every persisted offer still contains its returned date, flight, stock and
    price evidence.
    """
    today = today or date.today()
    rows = []
    for slug, (departure, arrival) in ROUTES.items():
        for offset in range(HORIZON_DAYS):
            # Landing defaults begin three days ahead; start two days ahead so
            # each queried departure remains future at normal run time.
            start = today + timedelta(days=offset + 2)
            for nights in NIGHTS:
                end = start + timedelta(days=nights)
                stable = f'{slug}:{start.isoformat()}:{nights}'.encode()
                assigned = int(hashlib.sha256(stable).hexdigest()[:8], 16) % SHARDS
                if shard is None or assigned == shard:
                    rows.append((slug, assigned, {
                        'searchKey': '', 'departure': departure, 'arrival': arrival,
                        'departureDate': start.isoformat(), 'arrivalDate': end.isoformat(),
                        'flightClass': 1,
                        'passengers': [{'adultCount': 2, 'childAges': [0, 0, 0, 0, 0]}],
                        'filters': {'pagination': {'pageIndex': 1, 'pageSize': PAGE_SIZE},
                                    'sortType': 0, 'isAscending': False, 'text': '',
                                    'filterGroups': {}},
                    }))
    return rows


class EligashtCrawler(BaseTravelCrawler):
    normalizer_version = VERSION

    def __init__(self, *, db=None, archive_db=None, max_requests=650, seconds=1200,
                 delay=.9, force_refresh=False, shard=None, today=None):
        if db and archive_db:
            raise ValueError('Specify db or archive_db, not both')
        self.path = Path(db or archive_db) if (db or archive_db) else agency_data_dir('eligasht') / 'archive.sqlite3'
        self.store = None
        self.client = Client(max_requests=max_requests, seconds=seconds, delay=delay)
        self.archive_only = False
        self.force_refresh = force_refresh
        self.shard = shard
        self.today = today
        self.counts = {'finished': 0, 'positive': 0, 'empty': 0, 'pending': 0,
                       'failed': 0, 'skipped_fresh': 0, 'pages': 0, 'dropped_stock': 0}
        self.budget_exhausted = False

    @property
    def agency(self):
        return AGENCY

    @property
    def capabilities(self):
        return CrawlerCapabilities(
            fixed_departures=True, transport_details=True, availability=True,
            hotel_options=True, room_rates=True, traveler_rates=False,
            search_filters={'origin_city': 'exact', 'destination': 'exact',
                            'dates': 'exact', 'duration': 'exact', 'price': 'partial',
                            'transport': 'exact', 'availability': 'exact', 'stars': 'partial',
                            'meal_plan': 'partial', 'live_quote': False})

    def _store(self):
        if not self.store:
            self.store = Store(self.path)
        return self.store

    async def _finished_page(self, query):
        # The first source response starts an asynchronous search and returns
        # result.search.searchKey.  Subsequent polls must carry that exact key;
        # polling the original empty key starts over and stays pending.
        poll = query
        for _ in range(20):
            data = await self.client.search(poll)
            result = data.get('result') or {}
            if result.get('isFinished'):
                return data
            key = ((result.get('search') or {}).get('searchKey'))
            if not key:
                return data
            poll = {**poll, 'searchKey': key}
        return data

    @staticmethod
    def _flight_ids(result):
        return tuple(str((result.get(key) or {}).get('id') or '') for key in ('departureFlight', 'arrivalFlight'))

    def _assert_page(self, data, page, total, flight_ids):
        result = data.get('result') or {}; hotels = result.get('hotels') or {}; pagination = hotels.get('pagination') or {}
        if not result.get('isFinished'): raise SourceError('source_page_unfinished')
        # Empty completed searches may omit pagination fields; there is no page snapshot to mix.
        if total == 0: return
        if int(pagination.get('pageIndex') or page) != page or int(pagination.get('pageSize') or PAGE_SIZE) != PAGE_SIZE:
            raise SourceError('source_page_contract_changed')
        if int(pagination.get('totalCount') or 0) != total or self._flight_ids(result) != flight_ids:
            raise SourceError('source_page_snapshot_mismatch')

    async def _collect_window(self, query):
        """Capture a complete replacement generation, then promote atomically."""
        key = window_key(query); generation = self._store().begin_capture(key)
        data = await self._finished_page(query); result = data.get('result') or {}
        if not result.get('isFinished'): return data, 'pending', 'search_not_finished'
        hotels = result.get('hotels') or {}; pagination = hotels.get('pagination') or {}; total=int(pagination.get('totalCount') or 0)
        pages=(total + PAGE_SIZE - 1)//PAGE_SIZE; self.counts['pages'] += pages
        flight_ids=self._flight_ids(result); completed_key=((result.get('search') or {}).get('searchKey'))
        if not completed_key and total: raise SourceError('missing_completed_search_key')
        seen=set(); self._assert_page(data,1,total,flight_ids)
        for item in hotels.get('items') or []:
            ident=str(item.get('id') or '')
            if ident and ident in seen: raise SourceError('duplicate_hotel_row')
            seen.add(ident)
        self._store().save_capture_page(key,generation,1,data)
        for page in range(2,pages+1):
            page_query={**query,'searchKey':completed_key,'filters':{**query['filters'],'pagination':{'pageIndex':page,'pageSize':PAGE_SIZE}}}
            more=await self._finished_page(page_query); self._assert_page(more,page,total,flight_ids)
            for item in ((more.get('result') or {}).get('hotels') or {}).get('items') or []:
                ident=str(item.get('id') or '')
                if ident and ident in seen: raise SourceError('duplicate_hotel_row')
                seen.add(ident)
            self._store().save_capture_page(key,generation,page,more)
        if total and len(seen) != total: raise SourceError('missing_hotel_rows')
        # Install a capturing manifest before promotion.  Promotion then changes
        # only the active generation, never relies on a later refresh write.
        self._store().save(key,query,{'capture_generation':generation},utc(),'capturing',generation=generation)
        # Base search pages are independently promotable; rooms enrich later.
        self._store().promote_capture(key,generation,max(1,pages))
        manifest={**result,'hotels':{**hotels,'items':[],'pagination':{**pagination,'pageCount':pages,'totalCount':total}},'streamed_pages':pages,'room_expansions':0}
        return {**data,'result':manifest,'capture_generation':generation},('positive' if total else 'empty'),None

    async def _expand_rooms(self, key, query, data, remaining):
        """Add cached room choices without changing the promoted base search."""
        result=data.get('result') or {}; search_key=((result.get('search') or {}).get('searchKey'))
        flight_ids=self._flight_ids(result)
        if not search_key or not all(flight_ids): return 0
        hotels=[]
        for page in self._store().page_payloads(key):
            hotels.extend(((page.get('result') or {}).get('hotels') or {}).get('items') or [])
        if not hotels: return 0
        cursor=self._store().room_cursor(key)%len(hotels); limit=min(MAX_ROOM_EXPANSIONS_PER_WINDOW,remaining,len(hotels)); added=0
        for offset in range(limit):
            hotel=hotels[(cursor+offset)%len(hotels)]; hid=hotel.get('id')
            if not hid: continue
            # Existing fresh expansion is reused; the cursor still advances fairly.
            if self._store().room_expansion(key,search_key,flight_ids,hid,datetime.now(timezone.utc)): continue
            rooms=await self.client.rooms({'searchKey':search_key,'hotelId':hid,'departureFlightId':flight_ids[0],'arrivalFlightId':flight_ids[1]})
            self._store().save_room_expansion(key,search_key,flight_ids,hid,utc(),rooms); added+=1
        self._store().set_room_cursor(key,cursor+limit); return added

    async def _expand_flights(self, key, data, remaining):
        """Cache the observed public flight-alternative response without gating base rows."""
        result=data.get('result') or {}; search_key=((result.get('search') or {}).get('searchKey'))
        flight_ids=self._flight_ids(result)
        if not search_key or not all(flight_ids): return 0
        hotels=[]
        for page in self._store().page_payloads(key):
            hotels.extend(((page.get('result') or {}).get('hotels') or {}).get('items') or [])
        if not hotels: return 0
        cursor=self._store().flight_cursor(key)%len(hotels)
        limit=min(MAX_FLIGHT_EXPANSIONS_PER_WINDOW, remaining, len(hotels)); added=0
        for offset in range(limit):
            hotel=hotels[(cursor+offset)%len(hotels)]; room=hotel.get('room') or {}
            hotel_id=str(hotel.get('id') or '')
            # CDP proved the source get-tour-price/search-flights offerId equals
            # the search row's default roomId.  Do not use a hotel id here.
            offer_id=str(room.get('roomId') or '')
            if not hotel_id or not offer_id: continue
            body={'hotelId': hotel_id, 'offerId': offer_id, 'searchKey': search_key,
                  'departureFlightId': flight_ids[0], 'getArrivalFlights': False,
                  'filters': {'page': 1, 'sortType': 0, 'isAscending': False, 'filterGroups': {}}}
            alternative=await self.client.search_flights(body)
            self._store().save_flight_expansion(key,search_key,flight_ids,hotel_id,offer_id,utc(),alternative)
            added+=1
        self._store().set_flight_cursor(key,cursor+limit); return added

    async def refresh(self, scope, budget):
        self.archive_only = scope.archive_only
        if scope.archive_only:
            return
        shard = self.shard
        if shard is None:
            # A six-hour refresh run owns one deterministic quarter of the scope.
            shard = (datetime.now(timezone.utc).hour // 6) % SHARDS
        if not 0 <= shard < SHARDS:
            raise ValueError('invalid_eligasht_refresh_shard')
        room_remaining=MAX_ROOM_EXPANSIONS_PER_RUN
        flight_remaining=MAX_FLIGHT_EXPANSIONS_PER_RUN
        for _slug, _assigned, query in planned_windows(self.today, shard):
            key = window_key(query)
            if not self.force_refresh and self._store().fresh_terminal(key, datetime.now(timezone.utc)):
                self.counts['skipped_fresh'] += 1
                continue
            try:
                data, status, reason = await self._collect_window(query)
                self.counts[status] += 1
                if status == 'positive':
                    self.counts['finished'] += 1
                self._store().save(key, query, data, utc(), status, reason, generation=data.get('capture_generation'))
                if status == 'positive' and room_remaining:
                    try:
                        added=await self._expand_rooms(key,query,data,room_remaining)
                        room_remaining-=added; self.counts['room_expansions']=self.counts.get('room_expansions',0)+added
                    except Exception as exc:
                        self.counts['room_expansion_failures']=self.counts.get('room_expansion_failures',0)+1
                if status == 'positive' and flight_remaining:
                    try:
                        added=await self._expand_flights(key,data,flight_remaining)
                        flight_remaining-=added; self.counts['flight_expansions']=self.counts.get('flight_expansions',0)+added
                    except Exception as exc:
                        self.counts['flight_expansion_failures']=self.counts.get('flight_expansion_failures',0)+1
            except Exception as exc:  # persist every source failure; never erase coverage gaps
                self.counts['failed'] += 1
                self._store().save(key, query, None, utc(), 'failed', type(exc).__name__)
                if isinstance(exc, SourceError) and str(exc) == 'operation_budget_exhausted':
                    self.budget_exhausted = True
                    break
        # The transport can reach its hard cap while an additive layer absorbs
        # the final exception.  Report that incompleteness explicitly.
        if self.client.requests >= self.client.max_requests:
            self.budget_exhausted = True

    async def discover_tours(self, scope):
        for row in self._store().rows():
            if row['status'] not in ('positive', 'empty'):
                continue
            query = json.loads(row['query_json'])
            yield TourReference(id='eligasht:' + row['id'], agency_id='eligasht',
                source_url=f'https://www.eligasht.com/tours/{query["arrival"].lower()}',
                source_kind='api_search', source_key=row['id'])

    async def collect_tour(self, ref):
        row=self._store().db.execute('SELECT * FROM windows WHERE id=?',(ref.source_key,)).fetchone()
        if not row or not row['result_gzip']: raise ValueError('recapture_required')
        import gzip
        result=json.loads(gzip.decompress(row['result_gzip']))
        if result.get('streamed_pages') and self._store().page_count(ref.source_key) != result['streamed_pages']:
            raise ValueError('recapture_required_incomplete_pages')
        # Raw observations must remain serializable for base checkpoints. The collector
        # streams pages into SQLite; this bounded window materialization is offline only.
        source_result=result.get('result') or {}; search_key=((source_result.get('search') or {}).get('searchKey') or '')
        # Checkpoints carry references rather than a duplicate all-page object.
        # The normalizer consumes archived pages one at a time.
        return RawTourObservation(reference=ref,observed_at=row['observed_at'],payload={'query':json.loads(row['query_json']),'result':result,'archive_window_id':ref.source_key,'search_key':search_key})

    def normalize_tour(self, observation):
        payload=dict(observation.payload); result=payload.get('result') or {}; source_result=result.get('result') or {}
        key=payload.get('archive_window_id'); search_key=payload.get('search_key') or ((source_result.get('search') or {}).get('searchKey') or '')
        if key:
            payload['pages']=self._store().page_payloads(key)
            payload['room_pages']=self._store().room_expansion_map(key,search_key,self._flight_ids(source_result),datetime.now(timezone.utc))
            payload['flight_pages']=self._store().flight_expansion_map(key,search_key,self._flight_ids(source_result),datetime.now(timezone.utc))
            observation=RawTourObservation(reference=observation.reference,observed_at=observation.observed_at,payload=payload)
        return self.validate(normalize(observation))

    def coverage(self):
        rows = self._store().coverage() if self.store else {}
        return {'scope': '30-day source-search horizon, 3-7 nights, deterministic six-hour shard',
                'shard': self.shard, 'window_counts': self.counts, 'planned_windows_in_shard': len(planned_windows(self.today, self.shard if self.shard is not None else 0)),
                'budget_exhausted': self.budget_exhausted, 'persisted_window_statuses': rows, 'resource_bounds': self.client.metrics()}

    async def aclose(self):
        await self.client.close()
        if self.store:
            self.store.close()
            self.store = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *x):
        await self.aclose()

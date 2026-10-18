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
            hotel_options=True, room_rates=True, traveler_rates=True,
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

    async def _collect_window(self, query):
        """Persist each source page before requesting the next one.

        A completed window stores only compact search metadata in ``windows``;
        page payloads live separately in ``window_pages``. This bounds online
        collection memory to one API response, while offline normalization may
        deliberately materialize a single source window for contract output.
        """
        key = window_key(query)
        self._store().reset_pages(key)
        data = await self._finished_page(query)
        result = data.get('result') or {}
        if not result.get('isFinished'):
            return data, 'pending', 'search_not_finished'
        hotels_container = result.get('hotels') or {}
        pagination = hotels_container.get('pagination') or {}
        total = int(pagination.get('totalCount') or 0)
        pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
        self.counts['pages'] += pages
        self._store().save_page(key, 1, data)
        for page in range(2, pages + 1):
            page_query = {**query, 'filters': {**query['filters'],
                'pagination': {'pageIndex': page, 'pageSize': PAGE_SIZE}}}
            more = await self._finished_page(page_query)
            next_result = more.get('result') or {}
            if not next_result.get('isFinished'):
                raise SourceError('source_page_unfinished')
            self._store().save_page(key, page, more)
        # Do not retain all hotel rows in the manifest. The page count and
        # source total make any later collection gap auditable.
        manifest_result = {**result, 'hotels': {**hotels_container, 'items': [],
            'pagination': {**pagination, 'pageCount': pages, 'totalCount': total}},
            'streamed_pages': pages}
        return {**data, 'result': manifest_result}, ('positive' if total else 'empty'), None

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
                self._store().save(key, query, data, utc(), status, reason)
            except Exception as exc:  # persist every source failure; never erase coverage gaps
                self.counts['failed'] += 1
                self._store().save(key, query, None, utc(), 'failed', type(exc).__name__)
                if isinstance(exc, SourceError) and str(exc) == 'operation_budget_exhausted':
                    self.budget_exhausted = True
                    break

    async def discover_tours(self, scope):
        for row in self._store().rows():
            if row['status'] not in ('positive', 'empty'):
                continue
            query = json.loads(row['query_json'])
            yield TourReference(id='eligasht:' + row['id'], agency_id='eligasht',
                source_url=f'https://www.eligasht.com/tours/{query["arrival"].lower()}',
                source_kind='api_search', source_key=row['id'])

    async def collect_tour(self, ref):
        row = self._store().db.execute('SELECT * FROM windows WHERE id=?', (ref.source_key,)).fetchone()
        if not row or not row['result_gzip']:
            raise ValueError('recapture_required')
        import gzip
        result = json.loads(gzip.decompress(row['result_gzip']))
        if result.get('streamed_pages'):
            pages = list(self._store().page_payloads(ref.source_key))
            if len(pages) != result['streamed_pages']:
                raise ValueError('recapture_required_incomplete_pages')
            items = []
            for page in pages:
                items.extend(((page.get('result') or {}).get('hotels') or {}).get('items') or [])
            result = {**result, 'hotels': {**(result.get('hotels') or {}), 'items': items}}
        return RawTourObservation(reference=ref, observed_at=row['observed_at'],
            payload={'query': json.loads(row['query_json']), 'result': result})

    def normalize_tour(self, observation):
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

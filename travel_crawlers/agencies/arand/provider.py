"""Arand public fixed-departure provider using the shared crawl checkpoints."""
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from travel_crawlers.base import BaseTravelCrawler
from travel_crawlers.core.paths import agency_data_dir
from travel_crawlers.core.serialization import utc
from travel_crawlers.domain import CrawlerCapabilities, RawTourObservation, TourReference

from .extract import VERSION as EXTRACT_VERSION, detail, listing
from .http import Client, SourceError
from .normalize import AGENCY, VERSION, fresh, normalize
from .scope import link, tour_id
from .sitemap import Inventory
from .store import Store

SEEDS = {i:f'https://arandtour.com/tourlist.cfm?type={i}' for i in (1,2,3,4)}


class ArandCrawler(BaseTravelCrawler):
    normalizer_version=VERSION

    def __init__(self, *, db=None, archive_db=None, max_requests=1000, seconds=1800, delay=.8, force_refresh=False):
        if db and archive_db:
            raise ValueError('Specify db or archive_db, not both')
        self.path=Path(db or archive_db) if (db or archive_db) else agency_data_dir('arand')/'archive.sqlite3'
        self.store=None
        self.client=Client(max_requests=max_requests, seconds=seconds, delay=delay)
        self.force_refresh=force_refresh
        self.archive_only=False
        self.discovery_count=0
        self.discovery_complete=False
        self.detail_reused=0

    @property
    def agency(self):return AGENCY

    @property
    def capabilities(self):
        return CrawlerCapabilities(fixed_departures=True, transport_details=True,
            availability=True, traveler_rates=True, refresh_supported=True,
            search_filters={'origin_city':'partial','destination':'partial','dates':'exact',
                'duration':'partial','price':'partial','transport':'partial','availability':'partial',
                'stars':'unsupported','meal_plan':'partial','live_quote':False})

    def _store(self):
        if self.store is None:self.store=Store(self.path)
        return self.store

    async def refresh(self, scope, budget):
        if len(scope.urls)>500 or any(not tour_id(x) for x in scope.urls):
            raise ValueError('Arand explicit scope requires at most 500 public tour URLs')
        self.client.delay=min(60,max(.8,budget.delay))
        self.archive_only=scope.archive_only
        store=self._store()
        if not scope.archive_only:
            records={}
            for category,url in SEEDS.items():
                html,final=await self.client.get(url)
                if urlsplit(final).path!='/tourlist.cfm' or final!=url:
                    raise ValueError('listing_redirect_drift')
                for card in listing(html,final,category):
                    row=records.setdefault(card['id'],{**card,'listing_urls':[],'categories':[]})
                    if final not in row['listing_urls']:row['listing_urls'].append(final)
                    if category not in row['categories']:row['categories'].append(category)
                if len(records)>500:raise ValueError('discovery_candidate_limit')
            store.commit_listings(records,utc())
            self.discovery_count=len(records);self.discovery_complete=True
            await Inventory(store).refresh(self.client)
            # Every sitemap-only ID is a dated noncurrent decision: no fresh
            # primary listing supports publication. This does not assert its
            # detail facts were reviewed.
            for row in store.db.execute('SELECT id FROM units WHERE listing_at IS NULL'):
                store.decision(row['id'],'noncurrent',['sitemap_only_no_primary_listing','detail_not_reviewed'])
        for url in scope.urls:
            store.add_url(tour_id(url),link(url,'https://arandtour.com/'))

    async def discover_tours(self,scope):
        ids=[tour_id(x) for x in scope.urls]
        for row in self._store().rows(ids,listed_only=not scope.archive_only):
            if scope.archive_only and not scope.urls and not self._store().get(row['id'])['raw_gzip']:
                continue
            yield TourReference(id='arand:'+row['id'],agency_id='arand',source_url=row['url'],
                source_kind='detail_page',source_key=row['id'])

    async def collect_tour(self,reference):
        if reference.agency_id!='arand' or tour_id(reference.source_url)!=reference.source_key:
            raise ValueError('Arand reference mismatch')
        store=self._store();row=store.get(reference.source_key)
        if not row:raise ValueError('Reference not discovered')
        cached=Store.raw(row)
        if self.archive_only:
            if cached is None:raise ValueError('No archived detail; use live crawl')
            data=cached;at=row['detail_at']
        elif cached is not None and cached.get('version') == EXTRACT_VERSION and not self.force_refresh and fresh(row['detail_at'],datetime.now(timezone.utc)):
            data=cached;at=row['detail_at'];self.detail_reused+=1
        else:
            try:
                html,final=await self.client.get(reference.source_url)
                if tour_id(final)!=reference.source_key:raise ValueError('detail_redirect_identity_drift')
                data=detail(html,final);at=utc();store.save(reference.source_key,data,at)
            except Exception as exc:
                if isinstance(exc,SourceError) and str(exc)=='operation_budget_exhausted':raise
                reason=str(exc) if isinstance(exc,SourceError) else type(exc).__name__
                store.fail(reference.source_key,reason)
                raise
        return RawTourObservation(reference=reference,observed_at=at,payload={
            'detail':data,'listing':json.loads(row['listing_json']) if row['listing_json'] else None,
            'listing_at':row['listing_at'],'sitemap':Inventory(store).provenance(row['url'])})

    def normalize_tour(self,observation):
        bundle=self.validate(normalize(observation))
        reasons=bundle.product.extra_attributes['qualification']
        self._store().decision(observation.reference.source_key,'current' if not reasons else
            'needs_semantic_review' if 'needs_semantic_review' in reasons and not set(reasons) &
            {'unsupported_listing_template','unsupported_event_template','missing_route_program'} else 'noncurrent',reasons)
        return bundle

    def coverage(self):
        store=self._store()
        return {'scope':'four observed primary listing categories; sitemap-only archive candidates',
            'listing_candidates':self.discovery_count,'listing_refresh_complete':self.discovery_complete,
            'sitemap':Inventory(store).summary(),'archive':store.summary(),
            'detail_cache_reused':self.detail_reused,'live_quotes':'unsupported',
            'resource_bounds':self.client.metrics()}

    async def aclose(self):
        await self.client.close()
        if self.store:self.store.close();self.store=None

    async def __aenter__(self):return self
    async def __aexit__(self,*exc):await self.aclose()

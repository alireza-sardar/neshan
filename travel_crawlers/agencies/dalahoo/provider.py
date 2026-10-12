"""Dalahoo BaseTravelCrawler: live public refresh and offline normalization."""
import json
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from travel_crawlers.base import BaseTravelCrawler
from travel_crawlers.core.paths import agency_data_dir
from travel_crawlers.core.serialization import utc
from travel_crawlers.domain import CrawlerCapabilities, TourReference, RawTourObservation
from .http import Client
from .store import Store
from .extract import listing, detail, trip_id
from .normalize import AGENCY, VERSION, normalize, fresh
from .scope import audit_url
from .sitemap import Inventory
from datetime import datetime, timezone

class DalahooCrawler(BaseTravelCrawler):
    normalizer_version=VERSION

    def __init__(self, *, db=None, max_requests=180, seconds=600, force_refresh=False, archive_db=None, cdp_url=None):
        if db and archive_db: raise ValueError('Specify db or archive_db, not both')
        self.path=Path(db or archive_db) if (db or archive_db) else agency_data_dir('dalahoo')/'archive.sqlite3'
        self.store=None
        self.client=Client(max_requests=max_requests,seconds=seconds)
        self.force_refresh=force_refresh
        self.archive_only=True
        self.discovery_count=0
        self.discovery_complete=False
        self.detail_reused=0
        self.frontier_truncated=False

    @property
    def agency(self): return AGENCY

    @property
    def capabilities(self):
        return CrawlerCapabilities(fixed_departures=True,traveler_rates=True,room_rates=True,
            transport_details=True,availability=True,refresh_supported=True)

    def _store(self):
        if self.store is None:self.store=Store(self.path)
        return self.store

    async def refresh(self,scope,budget):
        if len(scope.urls)>500 or any(not audit_url(url) or not trip_id(url) for url in scope.urls):
            raise ValueError('Dalahoo explicit scope requires at most 500 public trip URLs')
        self.archive_only=scope.archive_only
        self.client.delay=min(60,max(.8,budget.delay))
        store=self._store()
        if not scope.archive_only:
            records={}
            for type in (1,2,3):
                url=f'https://dalahoo.com/tourlist.cfm?type={type}'
                body,final=await self.client.get(url)
                if urlsplit(final).path!='/tourlist.cfm' or parse_qs(urlsplit(final).query).get('type')!=[str(type)]:
                    raise ValueError('listing_redirect_drift')
                for card in listing(body,final):
                    id=card['id']
                    if id not in records:records[id]={**card,'listing_urls':[]}
                    records[id]['listing_urls'].append(final)
                if len(records)>500:raise ValueError('discovery_frontier_limit')
            store.commit_listings(records,utc())
            self.discovery_count=len(records);self.discovery_complete=True
            await Inventory(store).refresh(self.client,force=self.force_refresh)
        for url in scope.urls:
            store.add_url(trip_id(url),url)

    async def discover_tours(self,scope):
        if not scope.archive_only and self.client.exhausted():return
        ids=[trip_id(url) for url in scope.urls]
        for i,row in enumerate(self._store().rows(ids,scope.archive_only)):
            if not scope.archive_only and self.client.exhausted():break
            if i>=10000:
                self.frontier_truncated=True
                break
            yield TourReference(id='dalahoo:'+row['id'],agency_id='dalahoo',source_url=row['url'],source_kind='detail_page',source_key=row['id'])

    async def collect_tour(self,reference):
        if reference.agency_id!='dalahoo' or trip_id(reference.source_url)!=reference.source_key:
            raise ValueError('Dalahoo reference mismatch')
        store=self._store();row=store.get(reference.source_key)
        if not row:raise ValueError('Reference not discovered')
        cached=Store.raw(row)
        if self.archive_only:
            if cached is None:raise ValueError('No archived detail; use live crawl')
            data=cached;at=row['detail_at']
        elif cached is not None and row['status']=='complete' and not self.force_refresh and fresh(row['detail_at'],datetime.now(timezone.utc)):
            data=cached;at=row['detail_at'];self.detail_reused+=1
        else:
            try:
                html,final=await self.client.get(reference.source_url)
                if trip_id(final)!=reference.source_key:raise ValueError('detail_redirect_identity_drift')
                data=detail(html,final);at=utc()
                store.save(reference.source_key,data,at)
            except Exception as exc:
                store.fail(reference.source_key,type(exc).__name__)
                raise
        return RawTourObservation(reference=reference,observed_at=at,payload={
            'detail':data,'listing':json.loads(row['listing_json']) if row['listing_json'] else None,'listing_at':row['listing_at'],
            'sitemap':Inventory(store).provenance(row['url'])})

    def normalize_tour(self,observation):return normalize(observation)

    def coverage(self):
        return {'scope':'Primary types 1/2/3 plus scoped sitemap trip candidates; current only individually qualified fixed departures',
            'listing_candidates':self.discovery_count,'listing_refresh_complete':self.discovery_complete,
            'candidate_frontier_truncated':self.frontier_truncated,
            'sitemap':Inventory(self.store).summary() if self.store else {'status':'not_checked'},
            'resource_budget_exhausted':self.client.exhausted(),
            'detail_cache_reused':self.detail_reused,'live_quotes':'unsupported','resource_bounds':self.client.metrics()}

    async def aclose(self):
        await self.client.close()
        if self.store:self.store.close();self.store=None

    async def __aenter__(self):return self
    async def __aexit__(self,*exc):await self.aclose()

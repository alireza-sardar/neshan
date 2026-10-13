"""Dalahoo BaseTravelCrawler: live public refresh and offline normalization."""
import asyncio
import json
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from travel_crawlers.base import BaseTravelCrawler
from travel_crawlers.core.paths import agency_data_dir
from travel_crawlers.core.serialization import utc
from travel_crawlers.domain import CrawlerCapabilities, TourReference, RawTourObservation
from .http import Client, RetiredTrip, SourceError
from .store import Store
from .extract import listing, detail, trip_id
from .normalize import AGENCY, VERSION, normalize, fresh
from .scope import audit_url
from .sitemap import Inventory
from .qualification import Qualification
from datetime import datetime, timezone

class DalahooCrawler(BaseTravelCrawler):
    normalizer_version=VERSION

    def __init__(self, *, db=None, max_requests=180, seconds=600, force_refresh=False, archive_db=None, cdp_url=None, qualify=False, listed_only=False):
        if db and archive_db: raise ValueError('Specify db or archive_db, not both')
        self.path=Path(db or archive_db) if (db or archive_db) else agency_data_dir('dalahoo')/'archive.sqlite3'
        self.store=None
        self.client=Client(max_requests=max_requests,seconds=seconds,concurrency=4 if qualify else 1)
        self.force_refresh=force_refresh
        self.archive_only=True
        self.discovery_count=0
        self.discovery_complete=False
        self.detail_reused=0
        self.frontier_truncated=False
        self.qualify=qualify
        self.listed_only=listed_only
        self.prefetched=None
        self.qualification_limit=0

    @property
    def agency(self): return AGENCY

    @property
    def capabilities(self):
        from .search_facts import FILTERS
        return CrawlerCapabilities(fixed_departures=True,traveler_rates=True,room_rates=True,
            transport_details=True,availability=True,refresh_supported=True,search_filters=FILTERS)

    def _store(self):
        if self.store is None:self.store=Store(self.path)
        return self.store

    async def refresh(self,scope,budget):
        self.prefetched=None
        if len(scope.urls)>500 or any(not audit_url(url) or not trip_id(url) for url in scope.urls):
            raise ValueError('Dalahoo explicit scope requires at most 500 public trip URLs')
        self.archive_only=scope.archive_only
        self.client.delay=min(60,max(.8,budget.delay))
        self.qualification_limit=budget.max_tours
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
        admitted=0;batch=[]
        async def collected(references):
            # Await the bounded batch; no detached tasks survive a yield.
            results=await asyncio.gather(*(self.collect_tour(r) for r in references),return_exceptions=True)
            for reference,result in zip(references,results):
                if isinstance(result,RetiredTrip):
                    Qualification(self.store,self.normalizer_version).retired(reference.source_key,result)
                elif isinstance(result,SourceError) and str(result)=='operation_budget_exhausted':
                    continue
                elif isinstance(result,Exception):
                    Qualification(self.store,self.normalizer_version).record(reference.source_key,
                        error=str(result) if isinstance(result,SourceError) else type(result).__name__)
                elif isinstance(result,BaseException):raise result
                else:
                    self.prefetched=result
                    yield reference
        for i,row in enumerate(self._store().rows(ids,scope.archive_only,self.listed_only)):
            if not scope.archive_only and self.client.exhausted():break
            if i>=10000:
                self.frontier_truncated=True
                break
            if self.qualify:
                if not Qualification(self.store,self.normalizer_version).due(self.store.get(row['id']),force=self.force_refresh):continue
                if self.qualification_limit and admitted>=self.qualification_limit:break
            reference=TourReference(id='dalahoo:'+row['id'],agency_id='dalahoo',source_url=row['url'],source_kind='detail_page',source_key=row['id'])
            if not self.qualify:yield reference;continue
            admitted+=1;batch.append(reference)
            if len(batch)==self.client.concurrency:
                async for r in collected(batch):yield r
                batch=[]
        if batch:
            async for r in collected(batch):yield r

    async def collect_tour(self,reference):
        if reference.agency_id!='dalahoo' or trip_id(reference.source_url)!=reference.source_key:
            raise ValueError('Dalahoo reference mismatch')
        if self.prefetched and self.prefetched.reference==reference:
            raw=self.prefetched;self.prefetched=None
            return raw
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
                if isinstance(exc,SourceError) and str(exc)=='operation_budget_exhausted':raise
                reason=str(exc) if isinstance(exc,SourceError) else type(exc).__name__
                store.fail(reference.source_key,reason)
                Qualification(store,self.normalizer_version).record(reference.source_key,error=reason)
                raise
        return RawTourObservation(reference=reference,observed_at=at,payload={
            'detail':data,'listing':json.loads(row['listing_json']) if row['listing_json'] else None,'listing_at':row['listing_at'],
            'sitemap':Inventory(store).provenance(row['url'])})

    def normalize_tour(self,observation):
        bundle=self.validate(normalize(observation))
        Qualification(self._store(),self.normalizer_version).record(observation.reference.source_key,bundle)
        return bundle

    def catalog_persisted(self,id):
        Qualification(self._store(),self.normalizer_version).persisted(id.removeprefix('dalahoo:'))

    def coverage(self):
        return {'scope':'Primary-listed candidates only' if self.listed_only else 'Primary types 1/2/3 plus scoped sitemap trip candidates; current only individually qualified fixed departures',
            'listing_candidates':self.discovery_count,'listing_refresh_complete':self.discovery_complete,
            'candidate_frontier_truncated':self.frontier_truncated,
            'sitemap':Inventory(self.store).summary() if self.store else {'status':'not_checked'},
            'qualification':Qualification(self.store,self.normalizer_version).summary() if self.store else {'status':'not_checked'},
            'resource_budget_exhausted':self.client.exhausted(),
            'detail_cache_reused':self.detail_reused,'live_quotes':'unsupported','resource_bounds':self.client.metrics()}

    async def aclose(self):
        self.prefetched=None
        await self.client.close()
        if self.store:self.store.close();self.store=None

    async def __aenter__(self):return self
    async def __aexit__(self,*exc):await self.aclose()

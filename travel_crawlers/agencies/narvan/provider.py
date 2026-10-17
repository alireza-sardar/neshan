"""Narvan public fixed-departure archive and conservative shared crawler."""
import json
from datetime import datetime,timezone
from pathlib import Path

from travel_crawlers.base import BaseTravelCrawler
from travel_crawlers.core.paths import agency_data_dir
from travel_crawlers.core.serialization import utc
from travel_crawlers.domain import CrawlerCapabilities,RawTourObservation,TourReference

from .extract import VERSION as EXTRACT_VERSION,category_listing,detail,listing
from .http import Client,SourceError
from .normalize import AGENCY,VERSION,fresh,normalize
from .scope import BASE,SEEDS,TOUR_CATEGORIES,canonical,tour_url
from .sitemap import Inventory
from .store import Store


class NarvanCrawler(BaseTravelCrawler):
    normalizer_version=VERSION

    def __init__(self,*,db=None,archive_db=None,max_requests=320,seconds=1200,delay=.8,force_refresh=False):
        if db and archive_db:raise ValueError('Specify db or archive_db, not both')
        self.path=Path(db or archive_db) if (db or archive_db) else agency_data_dir('narvan')/'archive.sqlite3'
        self.store=None
        self.client=Client(max_requests=max_requests,seconds=seconds,delay=delay)
        self.force_refresh=force_refresh
        self.archive_only=False
        self.discovery_count=0
        self.discovery_complete=False
        self.detail_reused=0
        self.admission_exhausted=False
        self.category_pages=0

    @staticmethod
    def _merge_listing(records,row,url):
        row=dict(row)
        row['listing_url']=url
        membership={k:row[k] for k in ('listing_url','selector','date_text','stock','sold_out','card_text')}
        previous=records.get(row['url'])
        if previous is None:
            if len({v['date_text'] for v in row['display_variants'] if v['date_text']})>1:
                row['date_text']=None;row['date_conflict']=True
            row['memberships']=[membership]
            records[row['url']]=row
            return
        if previous['id']!=row['id'] or previous['family']!=row['family']:
            raise ValueError('narvan_cross_listing_identity_conflict')
        previous['memberships'].append(membership)
        previous['rendered_count']+=row['rendered_count']
        previous['display_variants'].extend(v for v in row['display_variants']
            if v['date_text'] not in {p['date_text'] for p in previous['display_variants']})
        if previous.get('date_conflict'):
            pass
        elif previous['date_text'] is None and row['date_text']:
            previous['date_text']=row['date_text']
        elif row['date_text'] and previous['date_text']!=row['date_text']:
            previous['date_text']=None
            previous['date_conflict']=True
        if previous['stock']!=row['stock']:
            previous['stock']='unknown'
            previous['stock_conflict']=True
        previous['sold_out']=previous['sold_out'] or row['sold_out']

    @property
    def agency(self):return AGENCY

    @property
    def capabilities(self):
        return CrawlerCapabilities(fixed_departures=True,transport_details=True,
            availability=True,refresh_supported=True,
            search_filters={'origin_city':'partial','destination':'partial','dates':'partial',
                'duration':'partial','price':'partial','transport':'partial','availability':'partial',
                'stars':'unsupported','meal_plan':'unsupported','live_quote':False})

    def _store(self):
        if self.store is None:self.store=Store(self.path)
        return self.store

    async def refresh(self,scope,budget):
        if len(scope.urls)>300 or any(not tour_url(x) for x in scope.urls):
            raise ValueError('Narvan explicit scope requires at most 300 public tour URLs')
        self.client.delay=min(60,max(.8,budget.delay))
        self.archive_only=scope.archive_only
        store=self._store()
        if not scope.archive_only:
            if scope.urls and self.force_refresh:
                records={}
                for family,url in SEEDS.items():
                    body,final=await self.client.get(url)
                    if canonical(final)!=url:raise ValueError('narvan_listing_redirect_drift')
                    for row in listing(body,final,family):self._merge_listing(records,row,url)
                targets={tour_url(url) for url in scope.urls}
                store.refresh_selected_listings(records,targets,utc())
                self.discovery_count=len(targets & records.keys())
                self.discovery_complete=True
                return
            records={}
            await Inventory(store).refresh(self.client)
            for family,url in SEEDS.items():
                body,final=await self.client.get(url)
                if canonical(final)!=url:raise ValueError('narvan_listing_redirect_drift')
                for row in listing(body,final,family):
                    self._merge_listing(records,row,url)
            for slug in TOUR_CATEGORIES:
                root=BASE+'/'+slug+'/'
                if not store.db.execute('SELECT 1 FROM map_urls WHERE url=? AND map_url LIKE ?',
                    (root,'%product_cat-sitemap%')).fetchone():
                    raise ValueError('narvan_tour_category_not_in_declared_sitemap')
                queue=[root];seen=set()
                while queue:
                    url=queue.pop(0)
                    if url in seen:continue
                    if len(seen)>=32:raise ValueError('narvan_category_page_limit')
                    body,final=await self.client.get(url)
                    if canonical(final)!=url:raise ValueError('narvan_category_redirect_drift')
                    rows,links=category_listing(body,url)
                    seen.add(url);self.category_pages+=1
                    for row in rows:self._merge_listing(records,row,url)
                    for link in links:
                        if link.endswith('/page/1/'):
                            continue
                        if link not in seen and link not in queue:queue.append(link)
            store.commit_listings(records,utc())
            self.discovery_count=len(records);self.discovery_complete=True
            # A sitemap-only URL is not a positive current listing, even if its
            # detail can still be archived and normalized in this same run.
            for row in store.db.execute("SELECT id FROM units WHERE listing_at IS NULL AND family IN ('domestic','international')"):
                store.decision(row['id'],'noncurrent',['sitemap_only_no_primary_listing','detail_review_pending'])
        for url in scope.urls:
            canonical_url=tour_url(url)
            store.add_url(canonical_url,'international' if '/international/' in canonical_url else 'domestic')

    async def discover_tours(self,scope):
        store=self._store()
        ids=[]
        if scope.urls:
            for url in scope.urls:
                row=store.db.execute('SELECT id FROM units WHERE url=?',(tour_url(url),)).fetchone()
                if row:ids.append(row['id'])
        for row in store.rows(ids,listed_only=not scope.include_unlisted,include_aliases=self.force_refresh):
            if not scope.archive_only and (self.admission_exhausted or self.client.exhausted()):
                self.admission_exhausted=True
                break
            if scope.archive_only and Store.raw(store.get(row['id'])) is None:
                continue
            yield TourReference(id='narvan:'+row['id'],agency_id='narvan',source_url=row['url'],
                source_kind='detail_page',source_key=row['id'])

    async def collect_tour(self,reference):
        if reference.agency_id!='narvan' or tour_url(reference.source_url)!=reference.source_url:
            raise ValueError('narvan_reference_mismatch')
        store=self._store();row=store.get(reference.source_key)
        if not row or row['url']!=reference.source_url:raise ValueError('narvan_reference_not_discovered')
        cached=Store.raw(row)
        card=json.loads(row['listing_json']) if row['listing_json'] else None
        inactive_card=bool(card and (card['stock']=='outofstock' or card['sold_out']))
        if self.archive_only and cached is None:raise ValueError('no_archived_detail')
        if self.archive_only and cached and not all(k in cached for k in
                ('url','family','top','facts','program','services','product_meta')):
            raise ValueError('recapture_required')
        reusable=bool(self.archive_only and cached or cached and (cached.get('version')==EXTRACT_VERSION or
            inactive_card or row['listing_at'] is None and cached.get('version')=='narvan-dom-1') and not self.force_refresh
            and ((row['listing_at'] is None and row['detail_at'])
                or inactive_card
                or fresh(row['detail_at'],datetime.now(timezone.utc))))
        if reusable:
            data=cached;at=row['detail_at'];self.detail_reused+=1
        else:
            try:
                body,final=await self.client.get(reference.source_url)
                if canonical(final)!=reference.source_url:
                    target=tour_url(final)
                    if target and store.db.execute('SELECT 1 FROM units WHERE url=?',(target,)).fetchone():
                        store.record_alias(row['id'],row['url'],target,utc())
                        raise SourceError('archived_redirect_alias')
                    raise ValueError('narvan_detail_redirect_drift')
                data=detail(body,final,row['family'])
                if row['id'].startswith('post-') and 'post-'+str(data['source_id'])!=row['id']:
                    raise ValueError('narvan_detail_source_identity_drift')
                at=utc();store.save(row['id'],data,at)
            except Exception as exc:
                if isinstance(exc,SourceError) and str(exc)=='operation_budget_exhausted':
                    self.admission_exhausted=True
                    raise
                if not (isinstance(exc,SourceError) and str(exc)=='archived_redirect_alias'):
                    store.fail(row['id'],str(exc) if isinstance(exc,SourceError) else type(exc).__name__)
                raise
        return RawTourObservation(reference=reference,observed_at=at,payload={
            'detail':data,'listing':card,'listing_at':row['listing_at'],
            'listing_url':card['listing_url'] if card else None,
            'sitemap':Inventory(store).provenance(row['url'])})

    def normalize_tour(self,observation):
        bundle=self.validate(normalize(observation))
        reasons=bundle.product.extra_attributes['qualification']
        self._store().decision(observation.reference.source_key,
            'current' if not reasons else 'needs_semantic_review' if 'needs_semantic_review' in reasons
                and observation.payload.get('listing') else 'noncurrent',reasons)
        return bundle

    def coverage(self):
        store=self._store()
        return {'scope':'two aggregate listings, four declared paginated tour categories and sitemap; publication gated per product',
            'listing_candidates':self.discovery_count,'listing_refresh_complete':self.discovery_complete,
            'category_pages':self.category_pages,
            'sitemap':Inventory(store).summary(),'archive':store.summary(),
            'detail_cache_reused':self.detail_reused,'live_quotes':'unsupported',
            'request_budget_exhausted':self.admission_exhausted,
            'resource_bounds':self.client.metrics()}

    async def aclose(self):
        await self.client.close()
        if self.store:self.store.close();self.store=None

    async def __aenter__(self):return self
    async def __aexit__(self,*exc):await self.aclose()

"""Alibaba dated hotel-package and group-tour shared crawler."""
import json
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlencode

from travel_crawlers.base import BaseTravelCrawler
from travel_crawlers.core.paths import agency_data_dir
from travel_crawlers.core.serialization import utc
from travel_crawlers.core.sitemap import parse_sitemap
from travel_crawlers.domain import CrawlerCapabilities,RawTourObservation,TourReference

from .extract import group_record,package_context,package_record
from .http import Client,SourceError
from .normalize import AGENCY,VERSION,normalize
from .scope import CHUNK,GROUP_API,ORIGIN,PACKAGE_ROUTE,RESULT,clean_detail,source_url
from .store import Store


GROUP_PARAMS={
    'filters[$and][0][filters[group_tour_dates][start][$gt]]':datetime.now(timezone.utc).date().isoformat(),
    'filters[$and][1][filters[$and]][0][[position][$lte]]':'100',
    'filters[$and][1][filters[$and]][1][[capacity][$ne]]':'0',
    'populate':'album.image,group_tour_categories,sidebar,group_tour_destinations,group_tour_dates,group_tour_dates.prices,group_tour_dates.prices.priceItem',
    'sort[0]':'position:asc','pagination[pageSize]':'100','pagination[page]':'1','locale':'ab'}
DETAIL_POPULATE='redirect,album.image,sidebar,content.image,content.tileBlock,content.firstTable,group_tour_categories,group_tour_destinations,group_tour_dates,group_tour_dates.prices,group_tour_dates.prices.priceItem,content.secondTable'


class AlibabaCrawler(BaseTravelCrawler):
    normalizer_version=VERSION

    def __init__(self,*,db=None,archive_db=None,max_requests=120,seconds=300,delay=.9,now=None):
        if db and archive_db:raise ValueError('Specify db or archive_db, not both')
        self.path=Path(db or archive_db) if (db or archive_db) else agency_data_dir('alibaba')/'archive.sqlite3'
        self.client=Client(max_requests=max_requests,seconds=seconds,delay=delay)
        self.store=None
        self.archive_only=False
        self.now=now
        self.discovery_complete=False
        self.package_count=self.group_count=0

    @property
    def agency(self):return AGENCY

    @property
    def capabilities(self):
        return CrawlerCapabilities(fixed_departures=True,hotel_options=True,room_rates=True,
            traveler_rates=True,transport_details=True,availability=True,refresh_supported=True,
            search_filters={'origin_city':'partial','destination':'partial','dates':'exact','duration':'exact',
                'price':'partial','stars':'partial','meal_plan':'partial','transport':'partial',
                'availability':'partial','live_quote':False})

    def _store(self):
        if self.store is None:self.store=Store(self.path)
        return self.store

    async def _json(self,url):
        body,final=await self.client.get(url)
        try:return json.loads(body),final
        except json.JSONDecodeError:raise SourceError('invalid_json') from None

    async def _discovery_graph(self,store):
        for kind,url in [('robots',ORIGIN+'/robots.txt'),('sitemap',ORIGIN+'/sitemap.xml')]:
            store.add(kind,url)
            try:
                body,final=await self.client.get(url)
                if final!=url:raise SourceError(kind+'_redirect_drift')
                if kind=='robots':
                    maps=[line.split(':',1)[1].strip() for line in body.splitlines() if line.lower().startswith('sitemap:')]
                    store.finish(kind,url,{'declared_sitemaps':maps},utc())
                    for item in maps:store.add('sitemap',item,url)
                else:
                    is_index,urls=parse_sitemap(body)
                    store.finish(kind,url,{'is_index':is_index,'url_count':len(urls),
                        'tour_urls':[x for x in urls if '/tour' in x]},utc())
                    if is_index:
                        for item in urls:store.add('sitemap',item,url)
            except Exception as exc:
                store.finish(kind,url,{},utc(),str(exc) if isinstance(exc,SourceError) else type(exc).__name__)

    async def _groups(self,store):
        document,_=await self._json(GROUP_API+'?'+urlencode(GROUP_PARAMS))
        meta=document.get('meta',{}).get('pagination',{})
        if meta.get('pageCount')!=1 or meta.get('total')!=len(document.get('data') or []):
            raise SourceError('group_pagination_incomplete')
        for card in document.get('data') or []:
            attrs=card.get('attributes') or {};slug=attrs.get('slug')
            if not slug:continue
            categories=(attrs.get('group_tour_categories') or {}).get('data') or []
            category=next((str((x.get('attributes') or {}).get('slug') or '').strip('/') for x in categories
                if (x.get('attributes') or {}).get('slug')), 'days-tours')
            region=str(attrs.get('continent') or ('iran' if attrs.get('type')=='domestic' else 'all')).strip('/')
            url=f'{ORIGIN}/gtour/{category}/{region}/pdp/{str(slug).strip("/")}'
            params={'filters[slug][$eq]':slug,'populate':DETAIL_POPULATE,'locale':'ab'}
            detail,_=await self._json(GROUP_API+'?'+urlencode(params))
            record=group_record(detail)
            store.save('group:'+record['source_id'],'group',url,record,utc())
            self.group_count+=1

    async def _packages(self,store):
        chunk,_=await self._json(CHUNK+'?'+urlencode({'origin':'iran-isfahan','destination':'iran-kish_island'}))
        available=(chunk.get('result') or {}).get('availableSearch') or {}
        search_key=available.get('searchKey')
        if not search_key:raise SourceError('package_search_context_missing')
        result=None
        for _ in range(6):
            result,_=await self._json(RESULT+'?'+urlencode({'searchKey':search_key}))
            if (result.get('result') or {}).get('isFinished'):break
        context=package_context(chunk,result or {})
        if context['total_count']!=len(context['items']):raise SourceError('package_result_incomplete')
        for item in context['items']:
            try:record=package_record(context,item)
            except ValueError:continue
            key='package:'+context['origin_slug']+':'+context['destination_slug']+':'+str(record['hotel']['id'])
            store.save(key,'package',PACKAGE_ROUTE,record,utc());self.package_count+=1

    async def refresh(self,scope,budget):
        if len(scope.urls)>100 or any(source_url(x) is None for x in scope.urls):
            raise ValueError('Alibaba explicit scope accepts at most 100 public tour URLs')
        self.archive_only=scope.archive_only
        self.client.delay=min(60,max(.9,budget.delay))
        if scope.archive_only:return
        store=self._store()
        await self._discovery_graph(store)
        allowed={source_url(x) for x in scope.urls}
        if not allowed or any('/gtour/' in x for x in allowed):await self._groups(store)
        if not allowed or PACKAGE_ROUTE in allowed:await self._packages(store)
        self.discovery_complete=True

    async def discover_tours(self,scope):
        keys=set()
        if scope.urls:
            requested={source_url(x) for x in scope.urls}
            for row in self._store().rows():
                if row['url'] in requested:keys.add(row['id'])
        for row in self._store().rows(keys):
            yield TourReference(id='alibaba:'+row['id'],agency_id='alibaba',source_url=row['url'],
                source_kind='api',source_key=row['id'])

    async def collect_tour(self,reference):
        if reference.agency_id!='alibaba' or source_url(reference.source_url)!=reference.source_url:
            raise ValueError('alibaba_reference_mismatch')
        row=self._store().get(reference.source_key)
        if not row or row['url']!=reference.source_url:raise ValueError('alibaba_reference_not_discovered')
        payload=json.loads(row['payload'])
        if payload.get('version')!='alibaba-api-1':raise ValueError('recapture_required')
        return RawTourObservation(reference=reference,observed_at=row['observed_at'],payload={'record':payload})

    def normalize_tour(self,observation):
        bundle=self.validate(normalize(observation,now=self.now))
        self._store().decision(observation.reference.source_key,bundle.product.extra_attributes['qualification'])
        return bundle

    def coverage(self):
        return {'scope':'reviewed current group API page plus one explicit source-default Isfahan-Kish date/party search',
            'discovery_complete':self.discovery_complete,'group_records':self.group_count,'package_records':self.package_count,
            'archive':self._store().summary(),'resource_bounds':self.client.metrics(),'live_quotes':'unsupported'}

    async def aclose(self):
        await self.client.close()
        if self.store:self.store.close();self.store=None

    async def __aenter__(self):return self
    async def __aexit__(self,*_):await self.aclose()

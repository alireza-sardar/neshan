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
from .normalize import AGENCY,VERSION,merge_package_bundles,normalize,package_group_key
from .scope import CHUNK,GROUP_API,ORIGIN,PACKAGE_ROUTES,RESULT,package_windows,source_url
from .store import Store


GROUP_PARAMS={
    'filters[$and][0][filters[group_tour_dates][start][$gt]]':datetime.now(timezone.utc).date().isoformat(),
    'filters[$and][1][filters[$and]][0][[position][$lte]]':'100',
    'filters[$and][1][filters[$and]][1][[capacity][$ne]]':'0',
    'populate':'album.image,group_tour_categories,sidebar,group_tour_destinations,group_tour_dates,group_tour_dates.prices,group_tour_dates.prices.priceItem',
    'sort[0]':'position:asc','pagination[pageSize]':'100','pagination[page]':'1','locale':'ab'}
DETAIL_POPULATE='redirect,album.image,sidebar,content.image,content.tileBlock,content.firstTable,group_tour_categories,group_tour_destinations,group_tour_dates,group_tour_dates.prices,group_tour_dates.prices.priceItem,content.secondTable'


def bind_package_route(context,origin,destination,origin_name,destination_name):
    if (context.get('origin_slug'),context.get('destination_slug'))!=(origin,destination):
        raise SourceError('package_search_route_drift')
    return {**context,'origin_name':origin_name,'destination_name':destination_name}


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
        self.package_window_counts={'planned':0,'complete':0,'empty':0,'failed':0}
        self.package_group_rows={}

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

    async def _packages(self,store,routes):
        today=(self.now or datetime.now(timezone.utc)).date()
        for origin,destination,origin_name,destination_name,start,end,rooms in package_windows(today):
            route=ORIGIN+'/tour/'+origin+'/'+destination
            if routes and route not in routes:continue
            frontier_key=':'.join((origin,destination,start,end,rooms))
            self.package_window_counts['planned']+=1
            store.add('package_window',frontier_key,route)
            try:
                params={'origin':origin,'destination':destination,'from':start,'to':end,'rooms':rooms}
                chunk,_=await self._json(CHUNK+'?'+urlencode(params))
                available=(chunk.get('result') or {}).get('availableSearch') or {}
                returned=(available.get('origin'),available.get('destination'),str(available.get('from') or '')[:10],
                    str(available.get('to') or '')[:10],str(available.get('rooms') or ''))
                if returned!=(origin,destination,start,end,rooms):raise SourceError('package_search_scope_drift')
                if available.get('hasResult') is False:
                    store.finish('package_window',frontier_key,{'state':'empty','route':route,'from':start,'to':end,'rooms':rooms},utc())
                    self.package_window_counts['empty']+=1
                    continue
                search_key=available.get('searchKey')
                if not search_key:raise SourceError('package_search_context_missing')
                result=None
                for _ in range(6):
                    result,_=await self._json(RESULT+'?'+urlencode({'searchKey':search_key}))
                    if (result.get('result') or {}).get('isFinished'):break
                result_body=(result or {}).get('result') or {}
                if result_body.get('isFinished') and result_body.get('hasResult') is False:
                    store.finish('package_window',frontier_key,{'state':'empty','route':route,'from':start,
                        'to':end,'rooms':rooms},utc())
                    self.package_window_counts['empty']+=1
                    continue
                context=bind_package_route(package_context(chunk,result or {}),origin,destination,
                    origin_name,destination_name)
                if context['total_count']!=len(context['items']):raise SourceError('package_result_incomplete')
                for item in context['items']:
                    try:record=package_record(context,item)
                    except ValueError:continue
                    key='package:'+':'.join((origin,destination,start,end,rooms,str(record['hotel']['id'])))
                    store.save(key,'package',route,record,utc());self.package_count+=1
                store.finish('package_window',frontier_key,{'state':'complete','route':route,'from':start,'to':end,
                    'rooms':rooms,'items':len(context['items'])},utc())
                self.package_window_counts['complete']+=1
            except Exception as exc:
                store.finish('package_window',frontier_key,{'state':'failed','route':route,'from':start,'to':end,
                    'rooms':rooms},utc(),str(exc) if isinstance(exc,SourceError) else type(exc).__name__)
                self.package_window_counts['failed']+=1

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
        package_routes=allowed&PACKAGE_ROUTES
        if not allowed or package_routes:await self._packages(store,package_routes)
        self.discovery_complete=True

    async def discover_tours(self,scope):
        requested={source_url(x) for x in scope.urls}
        groups={};self.package_group_rows={}
        for row in self._store().rows():
            if requested and row['url'] not in requested:continue
            if row['kind']!='package':
                yield TourReference(id='alibaba:'+row['id'],agency_id='alibaba',source_url=row['url'],
                    source_kind='api',source_key=row['id'])
                continue
            record=json.loads(row['payload'])
            key=package_group_key(record)
            group=groups.setdefault(key,{'url':row['url'],'rows':[]})
            if group['url']!=row['url']:raise ValueError('alibaba_package_group_route_mismatch')
            group['rows'].append(row['id'])
        for key in sorted(groups):
            source_key='package-group:'+key;self.package_group_rows[source_key]=groups[key]['rows']
            yield TourReference(id='alibaba:'+source_key,agency_id='alibaba',source_url=groups[key]['url'],
                source_kind='api',source_key=source_key)

    async def collect_tour(self,reference):
        if reference.agency_id!='alibaba' or source_url(reference.source_url)!=reference.source_url:
            raise ValueError('alibaba_reference_mismatch')
        if reference.source_key.startswith('package-group:'):
            keys=self.package_group_rows.get(reference.source_key)
            if not keys:raise ValueError('alibaba_package_group_not_discovered')
            records=[]
            for key in keys:
                row=self._store().get(key)
                if not row or row['url']!=reference.source_url:raise ValueError('alibaba_reference_not_discovered')
                payload=json.loads(row['payload'])
                if payload.get('version')!='alibaba-api-1':raise ValueError('recapture_required')
                records.append({'source_key':key,'observed_at':row['observed_at'],'record':payload})
            return RawTourObservation(reference=reference,observed_at=max(x['observed_at'] for x in records),
                payload={'records':records})
        row=self._store().get(reference.source_key)
        if not row or row['url']!=reference.source_url:raise ValueError('alibaba_reference_not_discovered')
        payload=json.loads(row['payload'])
        if payload.get('version')!='alibaba-api-1':raise ValueError('recapture_required')
        return RawTourObservation(reference=reference,observed_at=row['observed_at'],payload={'record':payload})

    def normalize_tour(self,observation):
        if 'records' in observation.payload:
            bundles=[]
            for item in observation.payload['records']:
                reference=TourReference(id='alibaba:'+item['source_key'],agency_id='alibaba',
                    source_url=observation.reference.source_url,source_kind='api',source_key=item['source_key'])
                raw=RawTourObservation(reference=reference,observed_at=item['observed_at'],payload={'record':item['record']})
                bundle=self.validate(normalize(raw,now=self.now));bundles.append(bundle)
                self._store().decision(item['source_key'],bundle.product.extra_attributes['qualification'])
            return self.validate(merge_package_bundles(bundles))
        bundle=self.validate(normalize(observation,now=self.now))
        self._store().decision(observation.reference.source_key,bundle.product.extra_attributes['qualification'])
        return bundle

    def coverage(self):
        return {'scope':'reviewed current group API page plus six rolling reviewed route/date/party searches',
            'discovery_complete':self.discovery_complete,'group_records':self.group_count,'package_records':self.package_count,
            'package_windows':self.package_window_counts,
            'incomplete_package_windows':self.package_window_counts['failed']>0,
            'archive':self._store().summary(),'resource_bounds':self.client.metrics(),'live_quotes':'unsupported'}

    async def aclose(self):
        await self.client.close()
        if self.store:self.store.close();self.store=None

    async def __aenter__(self):return self
    async def __aexit__(self,*_):await self.aclose()

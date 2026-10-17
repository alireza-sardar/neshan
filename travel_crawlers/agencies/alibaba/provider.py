"""Alibaba dated hotel-package and group-tour shared crawler."""
import asyncio
import json
from datetime import date,datetime,timezone
from decimal import Decimal,InvalidOperation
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
from .scope import (CHUNK,GROUP_API,ORIGIN,PACKAGE_ROUTES,PACKAGE_SEEDS,PACKAGE_WINDOW_LIMIT,
    RESULT,TIMETABLE,TIMETABLE_DAYS,source_url,timetable_ranges)
from .store import Store


GROUP_POPULATE='album.image,group_tour_categories,sidebar,group_tour_dates.prices,group_tour_dates.prices.priceItem,group_tour_dates,group_tour_destinations'
DETAIL_POPULATE='redirect,album.image,sidebar,content.image,content.tileBlock,content.firstTable,group_tour_categories,group_tour_destinations,group_tour_dates,group_tour_dates.prices,group_tour_dates.prices.priceItem,content.secondTable'


def group_params(now,page=1):
    """Mirror /gtours/all: future membership only; classify capacity after capture."""
    return {'filters[$and][0][filters[group_tour_dates][start][$gt]]':now.date().isoformat(),
        'populate':GROUP_POPULATE,'pagination[pageSize]':'100','pagination[page]':str(page),'locale':'ab'}


def bind_package_route(context,origin,destination,origin_name,destination_name):
    if (context.get('origin_slug'),context.get('destination_slug'))!=(origin,destination):
        raise SourceError('package_search_route_drift')
    return {**context,'source_origin_name':context.get('origin_name'),
        'source_destination_name':context.get('destination_name'),
        'origin_name':origin_name,'destination_name':destination_name}


class AlibabaCrawler(BaseTravelCrawler):
    normalizer_version=VERSION

    def __init__(self,*,db=None,archive_db=None,max_requests=120,seconds=300,delay=.9,now=None,
            max_total_bytes=96*1024*1024):
        if db and archive_db:raise ValueError('Specify db or archive_db, not both')
        self.path=Path(db or archive_db) if (db or archive_db) else agency_data_dir('alibaba')/'archive.sqlite3'
        self.client=Client(max_requests=max_requests,seconds=seconds,delay=delay,
            max_total_bytes=max_total_bytes)
        self.store=None
        self.archive_only=False
        self.now=now
        self.discovery_complete=False
        self.package_count=self.group_count=0
        self.group_listing_counts={'source_items':0,'pages':0,'accepted_items':0,'rejected_items':0}
        self.group_rejection_reasons={}
        self.package_window_counts={'planned':0,'complete':0,'empty':0,'failed':0,'deferred':0,
            'source_items':0,'accepted_items':0,'rejected_items':0}
        self.package_rejection_reasons={}
        self.package_route_counts={'planned':0,'qualified':0,'empty':0,'failed':0}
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
        now=self.now or datetime.now(timezone.utc)
        listing_key=now.date().isoformat()
        store.add('group_listing',listing_key,ORIGIN+'/gtours/all')
        cards=[];page=1;expected_pages=expected_total=None
        while True:
            document,_=await self._json(GROUP_API+'?'+urlencode(group_params(now,page)))
            meta=document.get('meta',{}).get('pagination',{})
            rows=document.get('data')
            if not isinstance(rows,list):raise SourceError('group_listing_schema_drift')
            try:current_page=int(meta['page']);page_count=int(meta['pageCount']);total=int(meta['total'])
            except (KeyError,TypeError,ValueError):raise SourceError('group_pagination_missing') from None
            if current_page!=page or page_count<1 or total<0:raise SourceError('group_pagination_drift')
            if expected_pages is None:expected_pages,expected_total=page_count,total
            elif (page_count,total)!=(expected_pages,expected_total):raise SourceError('group_pagination_drift')
            cards.extend(rows);self.group_listing_counts['pages']+=1
            if page>=page_count:break
            page+=1
        if len(cards)!=expected_total:raise SourceError('group_pagination_incomplete')
        seen=set();accepted=[];rejected={}
        for index,card in enumerate(cards):
            attrs=card.get('attributes') or {};slug=attrs.get('slug')
            card_id=str(card.get('id') or '')
            if not slug or not card_id or card_id in seen:
                reason='group_listing_identity_missing' if not slug or not card_id else 'group_listing_duplicate'
                rejected[reason]=rejected.get(reason,0)+1
                self.group_rejection_reasons[reason]=self.group_rejection_reasons.get(reason,0)+1
                key='group-rejected:'+str(card_id or index)
                store.save(key,'group_rejected',ORIGIN+'/gtours/all',{'version':'alibaba-api-1',
                    'family':'group_rejected','reason':reason,'item':card},utc());store.decision(key,[reason])
                continue
            seen.add(card_id)
            categories=(attrs.get('group_tour_categories') or {}).get('data') or []
            category=next((str((x.get('attributes') or {}).get('slug') or '').strip('/') for x in categories
                if (x.get('attributes') or {}).get('slug')), 'days-tours')
            region=str(attrs.get('continent') or ('iran' if attrs.get('type')=='domestic' else 'all')).strip('/')
            url=f'{ORIGIN}/gtour/{category}/{region}/pdp/{str(slug).strip("/")}'
            params={'filters[slug][$eq]':slug,'populate':DETAIL_POPULATE,'locale':'ab'}
            detail,_=await self._json(GROUP_API+'?'+urlencode(params))
            try:record=group_record(detail)
            except ValueError as exc:
                reason=str(exc) or 'group_detail_invalid'
                rejected[reason]=rejected.get(reason,0)+1
                self.group_rejection_reasons[reason]=self.group_rejection_reasons.get(reason,0)+1
                key='group-rejected:'+card_id
                store.save(key,'group_rejected',url,{'version':'alibaba-api-1','family':'group_rejected',
                    'reason':reason,'item':card},utc());store.decision(key,[reason]);continue
            store.save('group:'+record['source_id'],'group',url,record,utc())
            accepted.append('group:'+record['source_id']);self.group_count+=1
        self.group_listing_counts.update(source_items=len(cards),accepted_items=len(accepted),
            rejected_items=sum(rejected.values()))
        if len(accepted)+sum(rejected.values())!=len(cards):raise SourceError('group_listing_reconciliation_failed')
        store.finish('group_listing',listing_key,{'state':'complete','source_items':len(cards),
            'items':len(accepted),'rejected':sum(rejected.values()),'rejection_reasons':rejected,
            'pages':expected_pages,'unit_ids':accepted},utc())

    async def _package_result(self,store,seed,start=None,end=None,rooms='2'):
        origin,destination,origin_name,destination_name=seed
        route=ORIGIN+'/tour/'+origin+'/'+destination
        requested_start=start or 'default';requested_end=end or 'default'
        frontier_key=':'.join((origin,destination,requested_start,requested_end,rooms))
        self.package_window_counts['planned']+=1
        store.add('package_window',frontier_key,route)
        try:
            params={'origin':origin,'destination':destination}
            if start and end:params.update(from_=start,to=end,rooms=rooms)
            query={('from' if k=='from_' else k):v for k,v in params.items()}
            chunk,_=await self._json(CHUNK+'?'+urlencode(query))
            available=(chunk.get('result') or {}).get('availableSearch') or {}
            if (available.get('origin'),available.get('destination'))!=(origin,destination):
                raise SourceError('package_search_route_drift')
            actual_start=str(available.get('from') or '')[:10]
            actual_end=str(available.get('to') or '')[:10]
            actual_rooms=str(available.get('rooms') or '')
            if start and (actual_start,actual_end,actual_rooms)!=(start,end,rooms):
                raise SourceError('package_search_scope_drift')
            if available.get('hasResult') is False:
                payload={'state':'empty','route':route,'from':actual_start or start,'to':actual_end or end,
                    'rooms':actual_rooms or rooms,'source_items':0,'items':0,'rejected':0}
                store.finish('package_window',frontier_key,payload,utc())
                self.package_window_counts['empty']+=1
                return 'empty',None
            search_key=available.get('searchKey')
            if not search_key:raise SourceError('package_search_context_missing')
            result=None
            for _ in range(12):
                result,_=await self._json(RESULT+'?'+urlencode({'searchKey':search_key}))
                if (result.get('result') or {}).get('isFinished'):break
                await asyncio.sleep(1.5)
            result_body=(result or {}).get('result') or {}
            if not result_body.get('isFinished'):raise SourceError('package_result_poll_incomplete')
            if result_body.get('isFinished') and result_body.get('hasResult') is False:
                payload={'state':'empty','route':route,'from':actual_start or start,'to':actual_end or end,
                    'rooms':actual_rooms or rooms,'source_items':0,'items':0,'rejected':0}
                store.finish('package_window',frontier_key,payload,utc())
                self.package_window_counts['empty']+=1
                return 'empty',None
            context=bind_package_route(package_context(chunk,result or {}),origin,destination,
                origin_name,destination_name)
            if context['total_count']!=len(context['items']):raise SourceError('package_result_incomplete')
            accepted=0;accepted_keys=[];rejected={}
            for index,item in enumerate(context['items']):
                try:record=package_record(context,item)
                except ValueError as exc:
                    reason=str(exc) or 'package_item_invalid'
                    rejected[reason]=rejected.get(reason,0)+1
                    self.package_rejection_reasons[reason]=self.package_rejection_reasons.get(reason,0)+1
                    rejected_id=str(item.get('id') or index)
                    key='package-rejected:'+':'.join((origin,destination,context['start'],context['end'],
                        str(context['party'] or rooms),rejected_id))
                    store.save(key,'package_rejected',route,{'version':'alibaba-api-1','family':'package_rejected',
                        'reason':reason,'search':{k:context.get(k) for k in ('origin_slug','destination_slug',
                            'origin_name','destination_name','start','end','nights','party','expiration')},
                        'item':item},utc())
                    store.decision(key,[reason])
                    continue
                key='package:'+':'.join((origin,destination,context['start'],context['end'],
                    str(context['party'] or rooms),str(record['hotel']['id'])))
                store.save(key,'package',route,record,utc());self.package_count+=1;accepted+=1;accepted_keys.append(key)
            source_items=len(context['items']);rejected_count=sum(rejected.values())
            if accepted+rejected_count!=source_items:raise SourceError('package_result_reconciliation_failed')
            payload={'state':'complete','route':route,'from':context['start'],'to':context['end'],
                'rooms':context['party'],'source_items':source_items,'items':accepted,
                'rejected':rejected_count,'rejection_reasons':rejected,'unit_ids':accepted_keys}
            store.finish('package_window',frontier_key,payload,utc())
            self.package_window_counts['complete']+=1
            self.package_window_counts['source_items']+=source_items
            self.package_window_counts['accepted_items']+=accepted
            self.package_window_counts['rejected_items']+=rejected_count
            prices=[]
            for item in context['items']:
                try:
                    value=Decimal(str(item.get('personPrice')))
                    if value>0:prices.append(value)
                except (InvalidOperation,TypeError,ValueError):pass
            return 'complete',{'context':context,'timetable_price':format(min(prices),'f') if prices else None}
        except Exception as exc:
            payload={'state':'failed','route':route,'from':start,'to':end,'rooms':rooms}
            store.finish('package_window',frontier_key,payload,utc(),
                str(exc) if isinstance(exc,(SourceError,ValueError)) and str(exc) else type(exc).__name__)
            self.package_window_counts['failed']+=1
            return 'failed',None

    async def _timetable(self,store,seed,default):
        origin,destination,_,_=seed;context=default['context'];route=ORIGIN+'/tour/'+origin+'/'+destination
        key=origin+':'+destination
        store.add('package_timetable',key,route)
        try:
            start=date.fromisoformat(context['start']);end=date.fromisoformat(context['end'])
            nights=max(1,(end-start).days)
            price=default.get('timetable_price')
            if not price:raise SourceError('package_timetable_price_missing')
            items={}
            today=(self.now or datetime.now(timezone.utc)).date()
            last=today.fromordinal(today.toordinal()+TIMETABLE_DAYS)
            for from_date,to_date in timetable_ranges(today,nights):
                document,_=await self._json('/'.join((TIMETABLE,origin,destination,from_date,to_date,price)))
                rows=(document.get('result') or {}).get('timeTableCalendarMinPriceItems')
                if not isinstance(rows,list):raise SourceError('package_timetable_schema_drift')
                for row in rows:
                    checkin=str(row.get('checkin') or '')[:10];checkout=str(row.get('checkout') or '')[:10]
                    try:day=date.fromisoformat(checkin);date.fromisoformat(checkout)
                    except ValueError:continue
                    if today<=day<=last and (row.get('hasAnyAvailableItem') is True or row.get('isSearchable') is True):
                        items[checkin]={k:row.get(k) for k in ('checkin','checkout','accommodationNights',
                            'personPrice','isSearchable','hasAnyAvailableItem')}
            ordered=[items[x] for x in sorted(items)]
            store.finish('package_timetable',key,{'state':'complete','route':route,'days':TIMETABLE_DAYS,
                'entries':ordered,'available_count':len(ordered)},utc())
            return ordered
        except Exception as exc:
            store.finish('package_timetable',key,{'state':'failed','route':route},utc(),
                str(exc) if isinstance(exc,SourceError) else type(exc).__name__)
            return None

    def _rotating_dates(self,store,seed,rows,default_start):
        origin,destination,_,_=seed;key=origin+':'+destination
        values=[row for row in rows if str(row.get('checkin') or '')[:10]!=default_start]
        if not values:return [],0
        today=(self.now or datetime.now(timezone.utc)).date()
        def offset(row):return (date.fromisoformat(str(row['checkin'])[:10])-today).days
        near=[row for row in values if 0<=offset(row)<=6]
        weekly=[]
        for target in (14,21,28):
            candidates=[row for row in values if row not in near and row not in weekly]
            if candidates:weekly.append(min(candidates,key=lambda row:(abs(offset(row)-target),offset(row))))
        ordered=near+weekly+[row for row in values if row not in near and row not in weekly]
        state=store.frontier('package_rotation',key)
        cursor=int(((state or {}).get('payload') or {}).get('cursor') or 0)%len(ordered)
        return ordered,cursor

    async def _packages(self,store,routes):
        seeds=[seed for seed in PACKAGE_SEEDS if not routes or ORIGIN+'/tour/'+seed[0]+'/'+seed[1] in routes]
        self.package_route_counts['planned']=len(seeds)
        route_data=[]
        for seed in seeds:
            status,default=await self._package_result(store,seed)
            if status=='complete':
                timetable=await self._timetable(store,seed,default)
                if timetable is None:self.package_route_counts['failed']+=1
                else:self.package_route_counts['qualified']+=1;route_data.append((seed,default,timetable))
            elif status=='empty':self.package_route_counts['empty']+=1
            else:self.package_route_counts['failed']+=1
            if self.client.exhausted():break
        capacity=max(0,PACKAGE_WINDOW_LIMIT-self.package_window_counts['planned'])
        plans=[]
        states={}
        for seed,default,rows in route_data:
            ordered,cursor=self._rotating_dates(store,seed,rows,default['context']['start'])
            states[(seed[0],seed[1])]={'ordered':ordered,'cursor':cursor,'selected':0,'blocked':False}
        while len(plans)<capacity:
            added=False
            for seed,default,rows in route_data:
                state=states[(seed[0],seed[1])]
                if state['blocked'] or not state['ordered'] or state['selected']>=11:continue
                row=state['ordered'][(state['cursor']+state['selected'])%len(state['ordered'])]
                plans.append((seed,row,state));state['selected']+=1;added=True
                if len(plans)>=capacity:break
            if not added:break
        attempted=0
        for seed,row,state in plans:
            if state['blocked']:
                continue
            start=str(row['checkin'])[:10];end=str(row['checkout'])[:10]
            attempted+=1
            status,_=await self._package_result(store,seed,start,end,'2')
            key=seed[0]+':'+seed[1]
            if status in {'complete','empty'}:
                cursor=(state['cursor']+1)%len(state['ordered'])
                state['cursor']=cursor
                store.add('package_rotation',key,ORIGIN+'/tour/'+seed[0]+'/'+seed[1])
                store.finish('package_rotation',key,{'cursor':cursor,'last_start':start},utc())
            else:state['blocked']=True
            if self.client.exhausted():break
        available=sum(len(rows) for _,_,rows in route_data)
        self.package_window_counts['deferred']=max(0,available-len(route_data)-attempted)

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
        current_package_ids=set()
        current_group_ids=set()
        now=self.now or datetime.now(timezone.utc)
        for listing in self._store().frontiers('group_listing'):
            payload=listing.get('payload') or {}
            if listing['status']!='complete' or payload.get('state')!='complete':continue
            try:checked=datetime.fromisoformat(str(listing.get('checked_at')).replace('Z','+00:00'))
            except (TypeError,ValueError):continue
            if checked.tzinfo is not None and 0<=(now-checked).total_seconds()<=86400:
                current_group_ids.update(payload.get('unit_ids') or [])
        for window in self._store().frontiers('package_window'):
            payload=window.get('payload') or {}
            if window['status']!='complete' or payload.get('state')!='complete':continue
            try:
                checked=datetime.fromisoformat(str(window.get('checked_at')).replace('Z','+00:00'))
            except (TypeError,ValueError):continue
            if checked.tzinfo is None or not 0<=(now-checked).total_seconds()<=86400:continue
            current_package_ids.update(payload.get('unit_ids') or [])
        for row in self._store().rows():
            if requested and row['url'] not in requested:continue
            if row['kind']=='group':
                if row['id'] not in current_group_ids:continue
                yield TourReference(id='alibaba:'+row['id'],agency_id='alibaba',source_url=row['url'],
                    source_kind='api',source_key=row['id'])
                continue
            if row['kind']!='package' or row['id'] not in current_package_ids:continue
            record=json.loads(row['payload'])
            try:expires=datetime.fromisoformat(str(record['search']['expiration']).replace('Z','+00:00'))
            except (KeyError,TypeError,ValueError):continue
            if expires.tzinfo is None or expires<=now:continue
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
        if observation.reference.source_key.startswith('group:'):
            self._store().choice_decisions(observation.reference.source_key,
                {str(item.source_departure_id):item.extra_attributes.get('qualification',[]) for item in bundle.departures})
        return bundle

    def coverage(self):
        return {'scope':'reviewed group API plus exact source-owned routes and bounded 30-day timetable cohort',
            'discovery_complete':self.discovery_complete,'group_records':self.group_count,'package_records':self.package_count,
            'group_listing':self.group_listing_counts,'group_rejection_reasons':self.group_rejection_reasons,
            'package_routes':self.package_route_counts,'package_windows':self.package_window_counts,
            'package_rejection_reasons':self.package_rejection_reasons,
            'incomplete_package_windows':self.package_window_counts['failed']>0 or self.package_route_counts['failed']>0,
            'archive':self._store().summary(),'resource_bounds':self.client.metrics(),'live_quotes':'unsupported'}

    async def aclose(self):
        await self.client.close()
        if self.store:self.store.close();self.store=None

    async def __aenter__(self):return self
    async def __aexit__(self,*_):await self.aclose()

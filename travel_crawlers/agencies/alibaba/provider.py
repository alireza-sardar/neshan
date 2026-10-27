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
from .scope import (CALENDAR_EVENTS,CHUNK,GROUP_API,ORIGIN,PACKAGE_DATE_SHARDS,PACKAGE_HORIZON_DAYS,
    PACKAGE_ROUTES,PACKAGE_SEEDS,PACKAGE_WINDOW_LIMIT,RESULT,TIMETABLE,TIMETABLE_DAYS,
    package_pair_shard,source_url,timetable_ranges)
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
    # One grouped product uses two catalog write scopes (bundle + checkpoint),
    # so 100 operations bounds each durable transaction to about 50 products.
    catalog_write_batch_operations=100

    def __init__(self,*,db=None,archive_db=None,max_requests=300,seconds=1200,delay=.9,now=None,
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
        self.package_window_counts={'planned':0,'complete':0,'empty':0,'failed':0,'deferred':0,'resumed':0,
            'source_items':0,'accepted_items':0,'rejected_items':0}
        self.package_rejection_reasons={}
        self.package_route_counts={'planned':0,'qualified':0,'empty':0,'failed':0,
            'timetable_refreshed':0,'timetable_cached':0,'timetable_refresh_failed':0}
        self.package_route_nights={}
        self.package_group_rows={}
        self.package_date_shard={'scheduled':False,'cursor':None,'dates':[],'advanced':False}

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

    def _group_refresh_due(self,store):
        now=self.now or datetime.now(timezone.utc)
        latest=None
        for row in store.frontiers('group_listing'):
            if row['status']!='complete':continue
            try:checked=datetime.fromisoformat(str(row.get('checked_at')).replace('Z','+00:00'))
            except (TypeError,ValueError):continue
            if checked.tzinfo is not None and (latest is None or checked>latest):latest=checked
        return latest is None or (now-latest).total_seconds()>=18*3600

    async def _package_result(self,store,seed,start=None,end=None,rooms='2'):
        origin,destination,origin_name,destination_name=seed
        route=ORIGIN+'/tour/'+origin+'/'+destination
        requested_start=start or 'default';requested_end=end or 'default'
        frontier_key=':'.join((origin,destination,requested_start,requested_end,rooms))
        self.package_window_counts['planned']+=1
        store.add('package_window',frontier_key,route)
        diagnostic={'route':route,'from':start,'to':end,
            'nights':((date.fromisoformat(end)-date.fromisoformat(start)).days if start and end else None),
            'rooms':rooms}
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
            diagnostic={'route':route,'from':actual_start or start,'to':actual_end or end,
                'nights':((date.fromisoformat(actual_end)-date.fromisoformat(actual_start)).days
                    if actual_start and actual_end else None),
                'rooms':actual_rooms or rooms,'chunk_has_result':available.get('hasResult')}
            if available.get('hasResult') is False:
                payload={'state':'empty',**diagnostic,'poll_attempts':0,'result_is_finished':None,
                    'result_has_result':None,'result_error_code':None,'source_items':0,'items':0,'rejected':0}
                store.finish('package_window',frontier_key,payload,utc())
                self.package_window_counts['empty']+=1
                return 'empty',None
            search_key=available.get('searchKey')
            if not search_key:raise SourceError('package_search_context_missing')
            result=None;poll_attempts=0
            for _ in range(12):
                poll_attempts+=1
                result,_=await self._json(RESULT+'?'+urlencode({'searchKey':search_key}))
                if (result.get('result') or {}).get('isFinished'):break
                await asyncio.sleep(5)
            result_body=(result or {}).get('result') or {}
            result_items=result_body.get('plpItems') or []
            result_count=result_body.get('totalResultCount')
            result_error=(result_body.get('error') or {}).get('errorCode')
            diagnostic.update(poll_attempts=poll_attempts,result_is_finished=result_body.get('isFinished'),
                result_has_result=result_body.get('hasResult'),result_error_code=result_error)
            if not result_body.get('isFinished'):raise SourceError('package_result_poll_incomplete')
            if not result_items and result_count in {None,0}:
                payload={'state':'empty',**diagnostic,'source_items':0,'items':0,'rejected':0}
                store.finish('package_window',frontier_key,payload,utc())
                self.package_window_counts['empty']+=1
                return 'empty',None
            if not result_items:raise SourceError('package_result_incomplete')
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
            payload={'state':'complete',**diagnostic,'from':context['start'],'to':context['end'],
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
            payload={'state':'failed',**diagnostic}
            store.finish('package_window',frontier_key,payload,utc(),
                str(exc) if isinstance(exc,(SourceError,ValueError)) and str(exc) else type(exc).__name__)
            self.package_window_counts['failed']+=1
            return 'failed',None

    async def _route_scope(self,seed):
        origin,destination,_,_=seed
        chunk,_=await self._json(CHUNK+'?'+urlencode({'origin':origin,'destination':destination}))
        available=(chunk.get('result') or {}).get('availableSearch') or {}
        if (available.get('origin'),available.get('destination'))!=(origin,destination):
            raise SourceError('package_search_route_drift')
        detail=available.get('availableSearchDetail') or {}
        try:default_nights=int(detail.get('nights'))
        except (TypeError,ValueError):default_nights=0
        default_start=str(available.get('from') or '')[:10]
        default_end=str(available.get('to') or '')[:10]
        events_document,_=await self._json(CALENDAR_EVENTS+'?'+urlencode({
            'origin':origin,'destination':destination}))
        events=(events_document.get('result') or {}).get('availableCalendars')
        if not isinstance(events,list):raise SourceError('package_calendar_events_schema_drift')
        if len(events)>32:raise SourceError('package_calendar_events_limit')
        choices=[]
        for event in events:
            start=str(event.get('from') or '')[:10];end=str(event.get('to') or '')[:10]
            try:nights=(date.fromisoformat(end)-date.fromisoformat(start)).days
            except ValueError:continue
            if nights>0:choices.append({'checkin':start,'checkout':end,'accommodationNights':nights,
                'calendar_title':event.get('title')})
        if default_nights>0:
            try:
                if (date.fromisoformat(default_end)-date.fromisoformat(default_start)).days==default_nights:
                    choices.append({'checkin':default_start,'checkout':default_end,
                        'accommodationNights':default_nights,'calendar_title':None})
            except ValueError:pass
        return {'default':{'checkin':default_start,'checkout':default_end,'nights':default_nights,
            'rooms':available.get('rooms'),'hasResult':available.get('hasResult')},'choices':choices}

    async def _timetable(self,store,seed,default):
        origin,destination,_,_=seed;route=ORIGIN+'/tour/'+origin+'/'+destination
        key=origin+':'+destination
        store.add('package_timetable',key,route)
        try:
            scope=await self._route_scope(seed)
            nights_values={int(row['accommodationNights']) for row in scope['choices']
                if int(row.get('accommodationNights') or 0)>0}
            if not nights_values:raise SourceError('package_route_nights_missing')
            if len(nights_values)>8:raise SourceError('package_route_nights_limit')
            items={}
            today=(self.now or datetime.now(timezone.utc)).date()
            last=today.fromordinal(today.toordinal()+TIMETABLE_DAYS)
            for requested_nights in sorted(nights_values):
                for from_date,to_date in timetable_ranges(today,requested_nights):
                    document,_=await self._json('/'.join((TIMETABLE,origin,destination,from_date,to_date)))
                    rows=(document.get('result') or {}).get('timeTableCalendarMinPriceItems')
                    if not isinstance(rows,list):raise SourceError('package_timetable_schema_drift')
                    for source_row in rows:
                        checkin=str(source_row.get('checkin') or '')[:10]
                        checkout=str(source_row.get('checkout') or '')[:10]
                        try:
                            day=date.fromisoformat(checkin);date.fromisoformat(checkout)
                            actual_nights=int(source_row.get('accommodationNights'))
                        except (TypeError,ValueError):continue
                        if today<=day<=last:
                            row={k:source_row.get(k) for k in ('checkin','checkout','accommodationNights',
                                'personPrice','isSearchable','hasAnyAvailableItem')}
                            row.update(source='timetable',requested_nights=requested_nights)
                            items[(checkin,checkout,actual_nights)]=row
            for choice in scope['choices']:
                checkin=choice['checkin'];checkout=choice['checkout'];nights=int(choice['accommodationNights'])
                try:day=date.fromisoformat(checkin)
                except ValueError:continue
                item_key=(checkin,checkout,nights)
                if today<=day<=last:
                    if item_key in items:
                        items[item_key].update(calendar_event=True,calendar_title=choice.get('calendar_title'))
                    else:
                        items[item_key]={**choice,'personPrice':None,'isSearchable':None,
                            'hasAnyAvailableItem':None,'source':'calendar_event','calendar_event':True}
            ordered=[];rejections={}
            for item_key in sorted(items):
                row=items[item_key];reasons=[]
                try:
                    start=date.fromisoformat(str(row.get('checkin') or '')[:10])
                    end=date.fromisoformat(str(row.get('checkout') or '')[:10])
                    nights=int(row.get('accommodationNights'))
                except (TypeError,ValueError):
                    reasons.append('timetable_scope_invalid')
                else:
                    if end<=start or nights<=0 or (end-start).days!=nights:
                        reasons.append('timetable_stay_invalid')
                    if row.get('source')=='calendar_event':
                        reasons.append('calendar_event_requires_result')
                    else:
                        try:price_value=Decimal(str(row.get('personPrice')))
                        except (InvalidOperation,TypeError,ValueError):price_value=Decimal(0)
                        if price_value<=0:reasons.append('timetable_price_missing')
                        if row.get('hasAnyAvailableItem') is not True:
                            reasons.append('timetable_inventory_not_positive')
                search_candidate=not reasons or row.get('calendar_event') is True
                row={**row,'qualification':reasons,'search_candidate':search_candidate};ordered.append(row)
                for reason in reasons:rejections[reason]=rejections.get(reason,0)+1
            store.finish('package_timetable',key,{'state':'complete','route':route,'days':TIMETABLE_DAYS,
                'default':scope['default'],'source_nights':sorted(nights_values),'entries':ordered,
                'source_entries':len(ordered),'qualified_entries':sum(row['search_candidate'] for row in ordered),
                'rejection_reasons':rejections},utc())
            self.package_route_nights[key]=sorted(nights_values)
            return ordered
        except Exception as exc:
            store.finish('package_timetable',key,{'state':'failed','route':route},utc(),
                str(exc) if isinstance(exc,SourceError) else type(exc).__name__)
            return None

    def _cached_timetable(self,store,seed):
        origin,destination,_,_=seed
        row=store.frontier('package_timetable',origin+':'+destination)
        if not row or row['status']!='complete' or (row.get('payload') or {}).get('state')!='complete':return None
        try:checked=datetime.fromisoformat(str(row.get('checked_at')).replace('Z','+00:00'))
        except (TypeError,ValueError):return None
        now=self.now or datetime.now(timezone.utc)
        payload=row.get('payload') or {};entries=payload.get('entries')
        if checked.tzinfo is not None and 0<=(now-checked).total_seconds()<86400 and isinstance(entries,list):
            self.package_route_nights[origin+':'+destination]=list(payload.get('source_nights') or [])
            return entries
        return None

    def _package_seeds(self,store,routes):
        if routes:
            return [seed for seed in PACKAGE_SEEDS if ORIGIN+'/tour/'+seed[0]+'/'+seed[1] in routes]
        state=store.frontier('package_date_shard','scheduled')
        cursor=int(((state or {}).get('payload') or {}).get('cursor') or 0)%PACKAGE_DATE_SHARDS
        self.package_date_shard={'scheduled':True,'cursor':cursor,'dates':[],'advanced':False}
        return list(PACKAGE_SEEDS)

    def _recent_window_done(self,store,seed,row,rooms='2'):
        origin,destination,_,_=seed
        key=':'.join((origin,destination,str(row.get('checkin') or '')[:10],
            str(row.get('checkout') or '')[:10],rooms))
        window=store.frontier('package_window',key)
        if not window or window['status']!='complete':return False
        if (window.get('payload') or {}).get('state') not in {'complete','empty'}:return False
        try:checked=datetime.fromisoformat(str(window.get('checked_at')).replace('Z','+00:00'))
        except (TypeError,ValueError):return False
        now=self.now or datetime.now(timezone.utc)
        return checked.tzinfo is not None and 0<=(now-checked).total_seconds()<6*3600

    async def _packages(self,store,routes):
        seeds=self._package_seeds(store,routes)
        self.package_route_counts['planned']=len(seeds)
        route_data=[];routes_attempted=0
        scheduled=self.package_date_shard['scheduled'];cursor=self.package_date_shard['cursor']
        for index,seed in enumerate(seeds):
            routes_attempted+=1
            cached=self._cached_timetable(store,seed)
            refresh=not scheduled or index%PACKAGE_DATE_SHARDS==cursor
            timetable=await self._timetable(store,seed,None) if refresh else cached
            if refresh and timetable is not None:self.package_route_counts['timetable_refreshed']+=1
            elif not refresh:self.package_route_counts['timetable_cached']+=1
            elif cached is not None:
                timetable=cached;self.package_route_counts['timetable_refresh_failed']+=1
            if timetable is None:self.package_route_counts['failed']+=1
            elif any(row.get('search_candidate',not row.get('qualification')) for row in timetable):
                self.package_route_counts['qualified']+=1;route_data.append((seed,timetable))
            else:self.package_route_counts['empty']+=1
            if self.client.exhausted():break
        capacity=PACKAGE_WINDOW_LIMIT
        plans=[];today=(self.now or datetime.now(timezone.utc)).date()
        horizon=today.fromordinal(today.toordinal()+PACKAGE_HORIZON_DAYS-1)
        selected_dates=set()
        for seed,rows in route_data:
            for row in rows:
                try:day=date.fromisoformat(str(row.get('checkin') or '')[:10])
                except ValueError:continue
                try:nights=int(row.get('accommodationNights'))
                except (TypeError,ValueError):continue
                candidate=row.get('search_candidate',not row.get('qualification'))
                if (today<=day<=horizon and candidate and
                        (not scheduled or package_pair_shard(day.isoformat(),nights)==cursor)):
                    plans.append((seed,row));selected_dates.add(day.isoformat())
        plans.sort(key=lambda item:(str(item[1].get('checkin')),
            int(item[1].get('accommodationNights') or 0),item[0][0],item[0][1]))
        resumed=sum(self._recent_window_done(store,seed,row) for seed,row in plans) if scheduled else 0
        if resumed:
            plans=[(seed,row) for seed,row in plans if not self._recent_window_done(store,seed,row)]
        self.package_window_counts['resumed']=resumed
        truncated=len(plans)>capacity;plans=plans[:capacity]
        self.package_date_shard['dates']=sorted(selected_dates)
        attempted=0
        for seed,row in plans:
            start=str(row['checkin'])[:10];end=str(row['checkout'])[:10]
            attempted+=1
            status,_=await self._package_result(store,seed,start,end,'2')
            if self.client.exhausted():break
        qualified=sum(sum(row.get('search_candidate',not row.get('qualification')) for row in rows)
            for _,rows in route_data)
        self.package_window_counts['deferred']=max(0,qualified-len(plans)-resumed)
        if (scheduled and routes_attempted==len(seeds) and attempted==len(plans) and
                not truncated and not (self.client.exhausted() and self.package_window_counts['failed'])):
            next_cursor=(int(cursor)+1)%PACKAGE_DATE_SHARDS
            store.add('package_date_shard','scheduled',ORIGIN+'/tour')
            store.finish('package_date_shard','scheduled',{'cursor':next_cursor,
                'completed_shard':cursor,'dates':sorted(selected_dates),
                'horizon_days':PACKAGE_HORIZON_DAYS},utc())
            self.package_date_shard['advanced']=True

    async def refresh(self,scope,budget):
        if len(scope.urls)>100 or any(source_url(x) is None for x in scope.urls):
            raise ValueError('Alibaba explicit scope accepts at most 100 public tour URLs')
        self.archive_only=scope.archive_only
        self.client.delay=min(60,max(.9,budget.delay))
        if scope.archive_only:return
        store=self._store()
        await self._discovery_graph(store)
        allowed={source_url(x) for x in scope.urls}
        if any('/gtour/' in x for x in allowed) or (not allowed and self._group_refresh_due(store)):
            await self._groups(store)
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
            try:start=date.fromisoformat(str(payload.get('from') or '')[:10])
            except ValueError:continue
            if not now.date()<=start<=now.date().fromordinal(now.date().toordinal()+PACKAGE_HORIZON_DAYS-1):continue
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
                if payload.get('version') not in {'alibaba-api-1','alibaba-api-2','alibaba-api-3'}:raise ValueError('recapture_required')
                records.append({'source_key':key,'observed_at':row['observed_at'],'record':payload})
            return RawTourObservation(reference=reference,observed_at=max(x['observed_at'] for x in records),
                payload={'records':records})
        row=self._store().get(reference.source_key)
        if not row or row['url']!=reference.source_url:raise ValueError('alibaba_reference_not_discovered')
        payload=json.loads(row['payload'])
        if payload.get('version') not in {'alibaba-api-1','alibaba-api-2','alibaba-api-3'}:raise ValueError('recapture_required')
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
                'package_date_shard':self.package_date_shard,
            'package_route_nights':self.package_route_nights,
            'package_rejection_reasons':self.package_rejection_reasons,
            'incomplete_package_windows':self.package_window_counts['failed']>0 or self.package_route_counts['failed']>0,
            'archive':self._store().summary(),'resource_bounds':self.client.metrics(),'live_quotes':'unsupported'}

    async def aclose(self):
        await self.client.close()
        if self.store:self.store.close();self.store=None

    async def __aenter__(self):return self
    async def __aexit__(self,*_):await self.aclose()

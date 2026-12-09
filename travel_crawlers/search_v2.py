"""SQLite offer-level Mini App v2 queries; no upstream I/O or whole-bundle cache."""
import asyncio
import base64
import hashlib
import json
import math
import re
import sqlite3
import time
from collections import OrderedDict
from contextlib import closing
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator, field_validator
from travel_crawlers.catalog import DEFAULT_CATALOG, TourCatalog, canonical_json
from travel_crawlers.core import places
from travel_crawlers.core.serialization import utc
from travel_crawlers.domain import Model
from travel_crawlers.normalization import text_key
from travel_crawlers.search_projection import VERSION
from travel_crawlers import registry

RANKING_VERSION = 'agency-fair-best-2'
SQL_BUDGET_SECONDS = 8


def fair_priority(position, count, minimum):
    """Bounded square-root proportional interleaving within a relevance tier."""
    return (position - .5) / min(3.0, math.sqrt(count / minimum))


class SearchFilters(Model):
    agency_ids: list[str] = Field(default_factory=list,max_length=500)
    query: str | None = Field(default=None,max_length=200)
    origin_city_id: str | None = Field(default=None,max_length=100)
    destination_ids: list[str] = Field(default_factory=list,max_length=100)
    date_from: str | None = None
    date_to: str | None = None
    include_on_request_dates: bool = True
    duration_buckets: list[Literal['day_trip','1-3_nights','4-7_nights','8+_nights','flexible','unknown']] = Field(default_factory=list,max_length=100)
    nights_min: int | None = Field(default=None,ge=0,le=365)
    nights_max: int | None = Field(default=None,ge=0,le=365)
    trip_kinds: list[Literal['package','group_tour','day_trip','other']] = Field(default_factory=list,max_length=100)
    transport_modes: list[Literal['flight','train','bus','car','ferry','cruise','walking','other']] = Field(default_factory=list,max_length=100)
    meal_plans: list[str] = Field(default_factory=list,max_length=100)
    stars_min: float | None = Field(default=None,ge=0,le=5)
    price_max_irr: Decimal | None = Field(default=None,ge=0,le=Decimal('1000000000000000'))
    price_min_irr: Decimal | None = Field(default=None,ge=0,le=Decimal('1000000000000000'))
    availability: list[Literal['available','limited','sold_out','on_request','unknown']] = Field(default_factory=list,max_length=100)
    match_mode: Literal['relaxed','strict'] = 'relaxed'
    sort: Literal['best','price_asc','price_desc','departure','duration'] = 'best'
    cursor: str | None = Field(default=None,max_length=4096)
    limit: int = Field(default=20,ge=1,le=50)

    @field_validator('date_from','date_to')
    @classmethod
    def valid_date(cls,value):
        if value is not None and (len(value)!=10 or date.fromisoformat(value).isoformat()!=value):
            raise ValueError('Expected ISO calendar date')
        return value

    @field_validator('price_min_irr','price_max_irr',mode='before')
    @classmethod
    def exact_money(cls,value):
        if isinstance(value,float):raise ValueError('Use decimal strings for price bounds')
        return value

    @field_validator('destination_ids','meal_plans')
    @classmethod
    def bounded_values(cls,values):
        if any(not v or len(v)>100 for v in values):raise ValueError('Invalid filter value')
        return sorted(set(values))

    @field_validator('agency_ids')
    @classmethod
    def registered_agencies(cls, values):
        if any(not value or len(value)>100 for value in values):
            raise ValueError('Invalid agency id')
        enabled = {spec.slug for spec in registry.tours_agencies()}
        unknown = sorted(set(values)-enabled)
        if unknown:
            raise ValueError('Unknown or Tours-disabled agency id: '+', '.join(unknown))
        return sorted(set(values))

    @model_validator(mode='after')
    def ranges(self):
        for a,b in [('date_from','date_to'),('nights_min','nights_max'),('price_min_irr','price_max_irr')]:
            low,high=getattr(self,a),getattr(self,b)
            if low is not None and high is not None and low>high:raise ValueError('Reversed range')
        if self.origin_city_id and (self.origin_city_id not in places.BY_ID or places.BY_ID[self.origin_city_id]['kind']!='city'):
            raise ValueError('Unknown origin city')
        if any(id not in places.BY_ID for id in self.destination_ids):raise ValueError('Unknown destination')
        return self

    def normalized(self):
        value=self.model_dump(mode='json',exclude={'cursor'})
        for key,v in value.items():
            if isinstance(v,list):value[key]=sorted(set(v))
        value['query']=text_key(value['query']) or None
        return value


class DetailFilters(SearchFilters):
    offer_id: str | None = Field(default=None,max_length=200)
    option_date: str | None = None

    @field_validator('option_date')
    @classmethod
    def valid_option_date(cls,value):
        if value is not None and (len(value)!=10 or date.fromisoformat(value).isoformat()!=value):
            raise ValueError('Expected ISO option date')
        return value


class OptionFilters(SearchFilters):
    offer_id: str | None = Field(default=None,max_length=200)
    direction: Literal['date_first','hotel_first'] = 'date_first'
    option_date: str | None = None
    accommodation_key: str | None = Field(default=None,max_length=500)
    hotel_query: str | None = Field(default=None,max_length=100)
    option_sort: Literal['price','stars','name'] = 'price'
    option_cursor: str | None = Field(default=None,max_length=4096)
    limit: int = Field(default=20,ge=1,le=20)

    @field_validator('option_date')
    @classmethod
    def valid_option_date(cls,value):
        if value is not None and (len(value)!=10 or date.fromisoformat(value).isoformat()!=value):
            raise ValueError('Expected ISO option date')
        return value


class CatalogChanged(ValueError):
    pass


class ProjectionRebuildNeeded(OSError):
    """The indexed offer facts cannot be interpreted by this reader."""
    pass


def consolidate_detail_offers(bundle, offers):
    """Group repeated source cards only when their actual choice facts agree."""
    by_id={offer.id:offer for offer in bundle.offers}
    groups={};visible=[];representative={}
    semantic_keys=('trip_kind','route','date','dates','duration','transport_modes',
                   'hotel','hotels','meal_plan','meal_plans','price','capabilities','quote_inputs')
    for value in offers:
        source=by_id[value['offer_id']]
        item_key=(source.extra_attributes or {}).get('item_key') if bundle.agency.id=='tahagasht' else None
        signature=(item_key,canonical_json({key:value.get(key) for key in semantic_keys}),
                   value['availability']['status'],value['matches_filters']) if item_key else None
        if signature and signature in groups:
            group=groups[signature]
            group['offer_ids'].append(value['offer_id'])
            representative[value['offer_id']]=group['offer_id']
        else:
            value['offer_ids']=[value['offer_id']]
            visible.append(value)
            representative[value['offer_id']]=value['offer_id']
            if signature:groups[signature]=value
    return visible,representative


class SearchBusy(OSError):
    pass


def manifest(agency):
    from importlib import import_module
    spec=registry.tours_agency(agency)
    if not spec.search_adapter:return {}
    try:
        return import_module(spec.search_adapter).FILTERS
    except Exception:
        return {}


def placeholders(values):
    return ','.join('?' for _ in values)


def place_parent_name_fa(place):
    """Use a reviewed Persian country label for foreign autocomplete parents."""
    country_code=place.get('country_code')
    if not country_code:return None
    foreign=country_code.upper()!='IR'
    if foreign:
        parent=places.BY_ID.get('place:'+country_code.lower())
        if not parent or parent.get('kind')!='country':return None
    else:
        parent=places.BY_ID.get(place.get('region_id'))
        if parent is None and country_code:
            parent=places.BY_ID.get('place:'+country_code.lower())
    if not parent or parent['id']==place['id']:return None
    name=parent.get('name_fa')
    if foreign and (not name or not any('\u0600'<=c<='\u06ff' for c in name) or
                    any('a'<=c.lower()<='z' for c in name)):
        return None
    return name


def reviewed_place_label(place):
    """Only reviewed Persian display labels are publishable as v2 place names."""
    name=place.get('name_fa') or ''
    return bool(re.search(r'[\u0600-\u06ff]',name)) and not re.search(r'[A-Za-z]',name)


def place_name_keys(place):
    return {(language,text_key(value)) for language,value in
            (('fa',place.get('name_fa')),('en',place.get('name_en'))) if value}


def predicates(filters, now, omit=None):
    """SQL expressions return 1 (match), 0 (contradiction), NULL (unknown)."""
    result=[]
    def add(name,sql,args=()):
        if name!=omit:result.append((name,sql,list(args)))
    def scalar(name,column,values,unknown=None):
        add(name,f'CASE WHEN {unknown or column+" IS NULL"} THEN NULL ELSE {column} IN ({placeholders(values)}) END',values)
    def members(name,facet,values):
        add(name,f'''CASE WHEN NOT EXISTS(SELECT 1 FROM offer_search_values v WHERE v.result_id=o.result_id AND v.facet=?) THEN NULL
              ELSE EXISTS(SELECT 1 FROM offer_search_values v WHERE v.result_id=o.result_id AND v.facet=? AND v.value IN ({placeholders(values)})) END''',[facet,facet,*values])
    if filters.query:
        add('query','instr(o.search_text,?)>0',[text_key(filters.query)])
    if filters.origin_city_id:members('origin_city','origin_cities',[filters.origin_city_id])
    if filters.destination_ids:
        all_country=all(places.BY_ID[id]['kind']=='country' for id in filters.destination_ids)
        complete="o.route_complete" if not all_country else "NOT EXISTS(SELECT 1 FROM json_each(json_extract(o.payload_json,'$.route.stops')) s WHERE json_extract(s.value,'$.country_code') IS NULL) AND json_array_length(json_extract(o.payload_json,'$.route.stops'))>0"
        add('destination',f'''CASE WHEN EXISTS(SELECT 1 FROM offer_search_values v WHERE v.result_id=o.result_id AND v.facet='destinations' AND v.value IN ({placeholders(filters.destination_ids)})) THEN 1
                 WHEN {complete} THEN 0 ELSE NULL END''',filters.destination_ids)
    if filters.date_from or filters.date_to:
        parts=['d.result_id=o.result_id','(d.valid_until IS NULL OR d.valid_until>?)'];args=[now]
        if filters.date_from:parts.append('COALESCE(d.end,d.start)>=?');args.append(filters.date_from)
        if filters.date_to:parts.append('d.start<=?');args.append(filters.date_to)
        parts.append("d.kind IN ('fixed','window') AND d.start IS NOT NULL")
        add('date',f'''CASE WHEN EXISTS(SELECT 1 FROM offer_search_dates d WHERE {' AND '.join(parts)}) THEN 1
            WHEN EXISTS(SELECT 1 FROM offer_search_dates d WHERE d.result_id=o.result_id AND d.kind='on_request') THEN {'NULL' if filters.include_on_request_dates else '0'}
            WHEN EXISTS(SELECT 1 FROM offer_search_dates d WHERE d.result_id=o.result_id AND d.start IS NOT NULL AND d.kind IN ('fixed','window')) THEN 0 ELSE NULL END''',args)
    if filters.duration_buckets:scalar('duration','o.bucket',filters.duration_buckets,"o.bucket='unknown'" if 'unknown' not in filters.duration_buckets else '0')
    if filters.nights_min is not None or filters.nights_max is not None:
        checks=[];args=[]
        for key,op in [('nights_min','>='),('nights_max','<=')]:
            if getattr(filters,key) is not None:checks.append('o.nights'+op+'?');args.append(getattr(filters,key))
        add('nights','CASE WHEN o.nights IS NULL THEN NULL ELSE '+' AND '.join(checks)+' END',args)
    if filters.trip_kinds:scalar('trip_kind','o.trip_kind',filters.trip_kinds,"o.trip_kind='other'" if 'other' not in filters.trip_kinds else '0')
    if filters.transport_modes:members('transport','transport_modes',filters.transport_modes)
    if filters.meal_plans:members('meal_plan','meal_plans',filters.meal_plans)
    if filters.stars_min is not None:add('stars','CASE WHEN o.stars IS NULL THEN NULL ELSE o.stars>=? END',[filters.stars_min])
    if filters.price_min_irr is not None or filters.price_max_irr is not None:
        checks=[];args=[]
        for key,op in [('price_min_irr','>='),('price_max_irr','<=')]:
            if getattr(filters,key) is not None:checks.append('decimal_cmp(o.price_irr,?)'+op+'0');args.append(str(getattr(filters,key)))
        add('price','CASE WHEN o.price_irr IS NULL THEN NULL ELSE '+' AND '.join(checks)+' END',args)
    if filters.availability:scalar('availability','o.availability',filters.availability,"o.availability='unknown'" if 'unknown' not in filters.availability else '0')
    return result


class UnifiedTours:
    def __init__(self,path=DEFAULT_CATALOG,*,quotes=None,clock=time.time):
        self.path=Path(path).resolve();self.quotes=quotes;self.clock=clock
        self.lock=asyncio.Lock();self.cache=OrderedDict();self.version_cache=None
        self.pending = 0

    def _connect(self):
        db=sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True,timeout=2)
        db.row_factory=sqlite3.Row;db.execute('PRAGMA cache_size=-4096')
        deadline = time.monotonic() + SQL_BUDGET_SECONDS
        db.set_progress_handler(lambda: int(time.monotonic() > deadline), 10000)
        db.create_function('decimal_cmp',2,lambda a,b:(Decimal(a)>Decimal(b))-(Decimal(a)<Decimal(b)))
        db.create_function('fair_priority',3,fair_priority,deterministic=True)
        db.create_function('normalized_title',2,lambda title,tour_id:text_key(title) or tour_id,deterministic=True)
        agency_order={spec.slug:i for i,spec in enumerate(registry.tours_agencies())}
        db.create_function('agency_order',1,lambda agency:agency_order.get(agency,len(agency_order)),deterministic=True)
        db.create_collation('DECIMAL',lambda a,b:(Decimal(a)>Decimal(b))-(Decimal(a)<Decimal(b)))
        db.execute('BEGIN')
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='offer_search'").fetchone():
            db.close();raise ProjectionRebuildNeeded('Offer index requires offline rebuild')
        row=db.execute("SELECT value FROM catalog_meta WHERE key='search_projection_version'").fetchone()
        if not row or row[0]!=VERSION:
            # A refresh may be rebuilding the projection in a separate
            # process. Keep serving the last readable projection instead of
            # taking the v2 search endpoint down; only a structurally missing
            # table/column requires the explicit rebuild response.
            required={r[1] for r in db.execute('PRAGMA table_info(offer_search)')}
            if not {'result_id','agency_id','family_id','qualified'}.issubset(required):
                db.close();raise ProjectionRebuildNeeded('Offer index requires offline rebuild')
        return db

    def _version(self,db,now):
        revision=db.execute("SELECT value FROM catalog_meta WHERE key='search_revision'").fetchone()
        enabled=tuple(spec.slug for spec in registry.tours_agencies())
        checkpoints=db.execute('SELECT MAX(updated_at) FROM checkpoints WHERE agency_id IN ('+placeholders(enabled)+')',enabled).fetchone()[0] if enabled else None
        projected={row[0] for row in db.execute("SELECT agency_id FROM search_agency_state WHERE status='ready'")}
        marker='' if projected==set(enabled) else ':'+','.join(enabled)
        signature=(revision[0] if revision else 0,checkpoints,enabled,marker,RANKING_VERSION)
        if self.version_cache and self.version_cache[:5]==signature and now<self.version_cache[5]:
            return self.version_cache[6]
        materialized=db.execute('''SELECT
            (SELECT value FROM catalog_meta WHERE key='search_materialized_transition'),
            (SELECT value FROM catalog_meta WHERE key='search_materialized_valid_until'),
            (SELECT value FROM catalog_meta WHERE key='search_materialized_dirty')''').fetchone()
        materialized_current=(materialized and materialized[1] and not materialized[2] and float(materialized[1])>now)
        if not enabled:
            transition=None;next_transition=now+86400
        elif materialized_current:
            transition=float(materialized[0]) if materialized[0] else None
            next_transition=float(materialized[1])
        else:
            scope='agency_id IN ('+placeholders(enabled)+')'
            transition=db.execute(f'''SELECT MAX(t) FROM (SELECT checked t FROM offer_search WHERE {scope} AND checked<=?
                UNION ALL SELECT checked+86400.000001 FROM offer_search WHERE {scope} AND checked+86400.000001<=?
                UNION ALL SELECT valid_until FROM offer_search WHERE {scope} AND valid_until<=?
                UNION ALL SELECT d.valid_until FROM offer_search_dates d JOIN offer_search o ON o.result_id=d.result_id
                    WHERE o.{scope} AND d.valid_until<=?)''',
                [*enabled,now,*enabled,now,*enabled,now,*enabled,now]).fetchone()[0]
            future=db.execute(f'''SELECT MIN(t) FROM (SELECT checked+86400.000001 t FROM offer_search WHERE {scope} AND checked+86400.000001>?
                UNION ALL SELECT valid_until FROM offer_search WHERE {scope} AND valid_until>?
                UNION ALL SELECT d.valid_until FROM offer_search_dates d JOIN offer_search o ON o.result_id=d.result_id
                    WHERE o.{scope} AND d.valid_until>?)''',[*enabled,now,*enabled,now,*enabled,now]).fetchone()[0]
            next_transition=future or now+86400
        # Version changes only at actual freshness/offer transitions, not each second.
        # Existing catalogs keep their cursor identity when their projected
        # agency set already equals the enabled registry. A registration toggle
        # without a catalog write still changes the version and cached facets.
        value=hashlib.sha256(f'{VERSION}:{RANKING_VERSION}:{revision[0] if revision else 0}:{transition}:{checkpoints}{marker}'.encode()).hexdigest()[:24]
        self.version_cache=(*signature,next_transition,value)
        return value

    def _base(self,filters,now):
        where='o.qualified=1 AND o.checked<=? AND o.checked>=? AND (o.valid_until IS NULL OR o.valid_until>?)'
        where+=" AND NOT EXISTS(SELECT 1 FROM catalog_meta m WHERE m.key='search_incompatible_'||o.agency_id AND m.value='1')"
        args=[now,now-86400,now]
        enabled=[spec.slug for spec in registry.tours_agencies()]
        if not enabled:return where+' AND 0',args
        where+=' AND o.agency_id IN ('+placeholders(enabled)+')';args+=enabled
        if filters.agency_ids:
            where+=' AND o.agency_id IN ('+placeholders(filters.agency_ids)+')';args+=filters.agency_ids
        return where,args

    def _materialized_scope(self,db,filters,now):
        """Return a safe precomputed scope for common card-stable searches."""
        dirty=db.execute("SELECT 1 FROM catalog_meta WHERE key='search_materialized_dirty'").fetchone()
        row=db.execute("SELECT value FROM catalog_meta WHERE key='search_materialized_valid_until'").fetchone()
        if dirty or not row or float(row[0])<=now:return None
        active=(filters.query or filters.origin_city_id or filters.date_from or filters.date_to or
                filters.duration_buckets or filters.nights_min is not None or filters.nights_max is not None or
                filters.trip_kinds or filters.transport_modes or filters.meal_plans or filters.stars_min is not None or
                filters.price_min_irr is not None or filters.price_max_irr is not None or filters.availability)
        if active:return None
        if not filters.destination_ids:return ('all','')
        if len(filters.destination_ids)==1:return ('destination',filters.destination_ids[0])
        return None

    def _materialized_facets(self,db,scope,agency_ids=None):
        scope_type,scope_value=scope
        counts={}
        enabled=agency_ids or [spec.slug for spec in registry.tours_agencies()]
        incompatible={row[0] for row in db.execute(
            "SELECT substr(key,length('search_incompatible_')+1) FROM catalog_meta "
            "WHERE key LIKE 'search_incompatible_%' AND value='1'"
        )}
        agencies=[agency for agency in enabled if agency not in incompatible]
        if scope_type=='destination':
            facet_scope='agency_destination';facet_values=[agency+'\x1f'+scope_value for agency in agencies]
        else:
            facet_scope='agency';facet_values=agencies
        if facet_values:
            for row in db.execute('''SELECT facet,value,SUM(count) count FROM offer_search_facets
                    WHERE scope_type=? AND scope_value IN ('''+placeholders(facet_values)+''')
                    GROUP BY facet,value''',[facet_scope,*facet_values]):
                counts.setdefault(row['facet'],{})[row['value']]=row['count']
        global_values={}
        for row in db.execute("SELECT facet,value,count FROM offer_search_facets WHERE scope_type='all' AND scope_value='' "):
            global_values.setdefault(row['facet'],{})[row['value']]=row['count']
        universe={key:set(values) for key,values in global_values.items()}
        universe.setdefault('origin_cities',set()).update(p['id'] for p in places.PLACES if p['kind']=='city')
        universe.setdefault('destinations',set()).update(p['id'] for p in places.PLACES)
        universe.setdefault('trip_kinds',set()).update(('package','group_tour','day_trip','other'))
        universe.setdefault('duration_buckets',set()).update(('day_trip','1-3_nights','4-7_nights','8+_nights','flexible','unknown'))
        universe.setdefault('transport_modes',set()).update(('flight','train','bus','car','ferry','cruise','walking','other'))
        universe.setdefault('stars',set()).update(str(float(i)) for i in range(1,6))
        # Preserve the reviewed display rule without reading offer identities.
        hidden=set()
        cities={}
        for p in places.PLACES:
            if p['kind']=='city' and reviewed_place_label(p):
                for key in place_name_keys(p):cities.setdefault((p.get('country_code'),key),[]).append(p)
        destination_counts=counts.get('destinations',{})
        for p in places.PLACES:
            if p['kind']!='province' or not reviewed_place_label(p):continue
            matches=[]
            for key in place_name_keys(p):matches.extend(cities.get((p.get('country_code'),key),()))
            if any(destination_counts.get(p['id'],0)==destination_counts.get(c['id'],0) for c in matches):hidden.add(p['id'])
        facets={}
        for facet in ('origin_cities','destinations','trip_kinds','duration_buckets','transport_modes','meal_plans','stars'):
            rows=[]
            for value in sorted(universe.get(facet,()),key=lambda v:(-counts.get(facet,{}).get(v,0),v)):
                p=places.BY_ID.get(value)
                if facet in ('origin_cities','destinations') and (not p or not reviewed_place_label(p) or value in hidden):continue
                rows.append(dict(id=value,count=counts.get(facet,{}).get(value,0),**({k:p[k] for k in ('kind','name_fa')} if p else {})))
            facets[facet]=rows
        facets['availability']=[dict(id=status,count=counts.get('availability',{}).get(status,0))
                                for status in ('available','limited','sold_out','on_request','unknown')]
        card_where=['scope_type=?','scope_value=?','agency_id IN ('+placeholders(agencies)+')']
        stats=db.execute('''SELECT MIN(price_min_irr COLLATE DECIMAL),MAX(price_max_irr COLLATE DECIMAL),
                MIN(date_min),MAX(date_max) FROM offer_search_cards WHERE '''+' AND '.join(card_where),
                [*scope,*agencies]).fetchone() if agencies else (None,None,None,None)
        facets['price_range_irr']=dict(min=stats[0],max=stats[1])
        facets['date_range']=dict(min=stats[2],max=stats[3])
        return facets

    def _search_materialized(self,db,filters,now,version,fingerprint,offset,scope):
        enabled=[spec.slug for spec in registry.tours_agencies() if not db.execute(
            "SELECT 1 FROM catalog_meta WHERE key=? AND value='1'",
            ('search_incompatible_'+spec.slug,)).fetchone()]
        where=['c.scope_type=?','c.scope_value=?','c.agency_id IN ('+placeholders(enabled)+')']
        args=[*scope,*enabled]
        if filters.agency_ids:
            where.append('c.agency_id IN ('+placeholders(filters.agency_ids)+')');args+=filters.agency_ids
        base=' AND '.join(where)
        counts=db.execute(f'SELECT agency_id,COUNT(*) n FROM offer_search_cards c WHERE {base} GROUP BY agency_id',args).fetchall()
        agency_counts={spec.slug:0 for spec in registry.tours_agencies()};agency_counts.update({r['agency_id']:r['n'] for r in counts})
        total=sum(agency_counts.values())
        select='o.*,c.option_count,c.product_count,c.hotel_count,c.stars_min card_stars_min,c.stars_max card_stars_max,c.duration_count,c.price_min_irr card_price_min,c.price_max_irr card_price_max,c.date_count,c.date_min,c.date_max'
        if scope[0]=='destination':select+=',1 m0'
        sort={'price_asc':'c.price_min_irr IS NULL,c.price_min_irr COLLATE DECIMAL ASC,c.family_id',
              'price_desc':'c.price_max_irr IS NULL,c.price_max_irr COLLATE DECIMAL DESC,c.family_id',
              'departure':'c.date_min IS NULL,c.date_min,c.family_id',
              'duration':'o.nights IS NULL,o.nights,o.days IS NULL,o.days,c.family_id'}.get(filters.sort)
        if filters.sort=='best':
            sql=f'''WITH cards AS (SELECT {select},normalized_title(json_extract(o.payload_json,'$.title'),o.tour_id) title_key
                    FROM offer_search_cards c JOIN offer_search o ON o.result_id=c.result_id WHERE {base}),
                titled AS (SELECT cards.*,ROW_NUMBER() OVER(PARTITION BY agency_id,title_key ORDER BY checked DESC,departure_sort IS NULL,departure_sort,result_id) same_title_position,
                    COUNT(*) OVER(PARTITION BY agency_id,title_key) same_title_count FROM cards),
                ranked AS (SELECT titled.*,ROW_NUMBER() OVER(PARTITION BY agency_id ORDER BY same_title_position>1,checked DESC,departure_sort IS NULL,departure_sort,result_id) agency_position,
                    COUNT(*) OVER(PARTITION BY agency_id) agency_size FROM titled),
                fair AS (SELECT ranked.*,MIN(agency_size) OVER() min_agency_size FROM ranked)
                SELECT * FROM fair ORDER BY fair_priority(agency_position,agency_size,min_agency_size),agency_order(agency_id),agency_id,result_id LIMIT ? OFFSET ?'''
        else:
            sql=f'''SELECT {select} FROM offer_search_cards c JOIN offer_search o ON o.result_id=c.result_id
                    WHERE {base} ORDER BY {sort} LIMIT ? OFFSET ?'''
        ps=predicates(filters,now)
        rows=db.execute(sql,args+[filters.limit,offset]).fetchall()
        results=[]
        for row in rows:
            value=self._public_result(row,ps,now,filters);value['card_id']=value['family_id']
            value['option_summary']=dict(option_count=row['option_count'],matched_option_count=row['option_count'],
                product_count=row['product_count'],hotel_count=row['hotel_count'],stars_min=row['card_stars_min'],
                stars_max=row['card_stars_max'],duration_count=row['duration_count'],price_min_irr=row['card_price_min'],
                price_max_irr=row['card_price_max'],date_count=row['date_count'],date_min=row['date_min'],date_max=row['date_max'])
            low=row['card_price_min'];high=row['card_price_max']
            if low is not None and value.get('family_axes') and 'price' in value['family_axes']:
                varied=high is not None and high!=low;value['price']={**value['price'],'per_person_irr':low,
                    'original':dict(amount=low,currency='IRR'),'components':[],'additional_costs':[],
                    'family_price_from':varied,'kind':('from' if varied else value['price']['kind']) if value['price']['kind']!='indicative' else 'indicative'}
            results.append(value)
        key=(version,fingerprint)
        if key not in self.cache:self.cache[key]=self._materialized_facets(db,scope,filters.agency_ids);self._trim_cache()
        token=base64.urlsafe_b64encode(canonical_json(dict(version=version,request=fingerprint,offset=offset+len(rows))).encode()).decode().rstrip('=') if offset+len(rows)<total else None
        return dict(results=results,total=total,next_cursor=token,catalog_version=version,agency_counts=agency_counts,
                    facets=self.cache[key],applied=filters.normalized(),warnings=self._warnings(db,filters,now))

    def _visible_place_ids(self,db,now,base=None,base_args=None):
        """Keep internal place identities while publishing distinct Persian choices."""
        if base is None:base,base_args=self._base(SearchFilters(),now)
        visible={p['id'] for p in places.PLACES if reviewed_place_label(p)}
        cities={}
        for place in places.PLACES:
            if place['kind']!='city' or place['id'] not in visible or not place.get('country_code'):continue
            for key in place_name_keys(place):
                cities.setdefault((place['country_code'],key),set()).add(place['id'])
        duplicate_pairs=[]
        for region in places.PLACES:
            if region['kind']!='province' or region['id'] not in visible or not region.get('country_code'):continue
            candidates=set()
            for key in place_name_keys(region):
                candidates.update(cities.get((region['country_code'],key),()))
            for city_id in candidates:
                duplicate_pairs.append((region['id'],city_id))
        # Read only the small set of potentially duplicate identities once. The
        # old per-pair correlated probes multiplied work on large offer matrices.
        candidate_ids=sorted({value for pair in duplicate_pairs for value in pair})
        represented={value:set() for value in candidate_ids}
        if candidate_ids:
            sql=f'''SELECT v.value,v.result_id FROM offer_search_values v JOIN offer_search o ON o.result_id=v.result_id
                WHERE {base} AND v.facet='destinations' AND v.value IN ({placeholders(candidate_ids)})'''
            for row in db.execute(sql,[*base_args,*candidate_ids]):represented[row['value']].add(row['result_id'])
        for region_id,city_id in duplicate_pairs:
            if region_id in visible and represented[region_id]==represented[city_id]:visible.remove(region_id)
        return visible

    def _select(self,filters,now,*,omit=None):
        ps=predicates(filters,now,omit)
        select="o.*"+''.join(',('+sql+') AS m'+str(i) for i,(_,sql,_) in enumerate(ps))
        select_args=[v for _,_,args in ps for v in args]
        where,where_args=self._base(filters,now)
        inner='SELECT '+select+' FROM offer_search o WHERE '+where
        # A selected destination needs positive place evidence. Relaxed matching
        # remains useful for secondary facts such as stars, dates and price.
        match=' AND '.join('m'+str(i)+('=1' if filters.match_mode=='strict' or name=='destination' else ' IS NOT 0')
                           for i,(name,_,_) in enumerate(ps)) or '1'
        return f'SELECT * FROM ({inner}) WHERE {match}',select_args+where_args,ps

    def _facets(self,db,filters,now):
        facets={}
        # Options come from the whole current catalog; counts alone are contextual.
        # No bundle JSON is read to form this bounded/version-cached universe.
        base,base_args=self._base(SearchFilters(),now)
        visible_places=self._visible_place_ids(db,now,base,base_args)
        universe={}
        for row in db.execute('SELECT v.facet,v.value FROM offer_search_values v JOIN offer_search o ON o.result_id=v.result_id WHERE '+base+' GROUP BY v.facet,v.value',base_args):
            universe.setdefault(row['facet'],set()).add(row['value'])
        # Contract enums and the reviewed gazetteer are bounded known choices.
        # Free-text meal plans retain only source-observed choices.
        universe.setdefault('origin_cities',set()).update(p['id'] for p in places.PLACES if p['kind']=='city')
        universe.setdefault('destinations',set()).update(p['id'] for p in places.PLACES)
        universe.setdefault('trip_kinds',set()).update(('package','group_tour','day_trip','other'))
        universe.setdefault('duration_buckets',set()).update(('day_trip','1-3_nights','4-7_nights','8+_nights','flexible','unknown'))
        universe.setdefault('transport_modes',set()).update(('flight','train','bus','car','ferry','cruise','walking','other'))
        universe.setdefault('stars',set()).update(str(float(i)) for i in range(1,6))
        enabled=[spec.slug for spec in registry.tours_agencies()]
        observed_scope='o.agency_id IN ('+placeholders(enabled)+')' if enabled else '0'
        for row in db.execute("SELECT v.facet,v.value FROM offer_search_values v JOIN offer_search o ON o.result_id=v.result_id WHERE "+observed_scope+
                              " AND v.facet IN ('meal_plans','stars') GROUP BY v.facet,v.value",enabled):
            universe.setdefault(row['facet'],set()).add(row['value'])
        groups={'origin_cities':'origin_city','destinations':'destination','trip_kinds':'trip_kind',
                'duration_buckets':'duration','transport_modes':'transport','meal_plans':'meal_plan','stars':'stars'}
        shared_counts=None
        if not predicates(filters,now):
            filtered_base,filtered_args=self._base(filters,now)
            shared_counts={}
            for row in db.execute(f'''SELECT v.facet,v.value,
                    COUNT(DISTINCT o.agency_id||X'1F'||o.family_id) n
                FROM offer_search o JOIN offer_search_values v ON v.result_id=o.result_id
                WHERE {filtered_base} GROUP BY v.facet,v.value''',filtered_args):
                shared_counts.setdefault(row['facet'],{})[row['value']]=row['n']
        for facet,omit in groups.items():
            if shared_counts is not None:counts=shared_counts.get(facet,{})
            else:
                sql,args,_=self._select(filters,now,omit=omit)
                counts={c['value']:c['n'] for c in db.execute(f'''SELECT v.value,COUNT(DISTINCT r.agency_id||X'1F'||r.family_id) n FROM ({sql}) r JOIN offer_search_values v
                      ON v.result_id=r.result_id WHERE v.facet=? GROUP BY v.value''',args+[facet])}
            rows=[]
            for value in sorted(universe.get(facet,()),key=lambda v:(-counts.get(v,0),v)):
                if facet in ('origin_cities','destinations') and value not in visible_places:continue
                p=places.BY_ID.get(value)
                rows.append(dict(id=value,count=counts.get(value,0),**({k:p[k] for k in ('kind','name_fa')} if p else {})))
            facets[facet]=rows
        sql,args,_=self._select(filters,now,omit='availability')
        counts=dict(db.execute(f"SELECT availability,COUNT(DISTINCT agency_id||X'1F'||family_id) FROM ({sql}) GROUP BY availability",args))
        facets['availability']=[dict(id=status,count=counts.get(status,0)) for status in ('available','limited','sold_out','on_request','unknown')]
        sql,args,_=self._select(filters,now,omit='price')
        row=db.execute(f'SELECT MIN(price_irr COLLATE DECIMAL),MAX(price_irr COLLATE DECIMAL) FROM ({sql})',args).fetchone()
        facets['price_range_irr']=dict(min=row[0],max=row[1])
        sql,args,_=self._select(filters,now,omit='date')
        row=db.execute(f'''SELECT MIN(d.start),MAX(COALESCE(d.end,d.start)) FROM ({sql}) r JOIN offer_search_dates d ON d.result_id=r.result_id
                          WHERE d.kind IN ('fixed','window') AND (d.valid_until IS NULL OR d.valid_until>?)''',args+[now]).fetchone()
        facets['date_range']=dict(min=row[0],max=row[1])
        return facets

    def _warnings(self,db,filters,now):
        warnings=[]
        active={p[0] for p in predicates(filters,now)}
        supported={'origin_city':'origin_city','destination':'destination','date':'dates','duration':'duration','nights':'duration','transport':'transport','meal_plan':'meal_plan','stars':'stars','price':'price','availability':'availability'}
        for agency in filters.agency_ids or [spec.slug for spec in registry.tours_agencies()]:
            capabilities=manifest(agency)
            if not capabilities:warnings.append(dict(agency_id=agency,code='unavailable',reason='search_adapter_unavailable'))
            row=db.execute('SELECT COUNT(*),MAX(checked) FROM offer_search WHERE agency_id=?',(agency,)).fetchone()
            if not row[0]:warnings.append(dict(agency_id=agency,code='unavailable'))
            elif row[1] is None or row[1]<now-86400:warnings.append(dict(agency_id=agency,code='stale'))
            else:
                base,args=self._base(SearchFilters(agency_ids=[agency]),now)
                if not db.execute('SELECT 1 FROM offer_search o WHERE '+base+' LIMIT 1',args).fetchone():
                    warnings.append(dict(agency_id=agency,code='empty'))
            failed=db.execute('SELECT 1 FROM search_agency_state WHERE agency_id=? AND status=\'failed\'',(agency,)).fetchone()
            if failed:warnings.append(dict(agency_id=agency,code='unavailable',reason='projection_refresh_failed'))
            # Individual failed checkpoints are retained for resumability. Only
            # the newest completed run represents this agency's refresh state.
            latest=db.execute('''SELECT status,summary_json FROM crawl_runs
                WHERE agency_id=? AND finished_at IS NOT NULL
                ORDER BY finished_at DESC LIMIT 1''',(agency,)).fetchone()
            if latest:
                try: summary=json.loads(latest[1] or '{}')
                except (TypeError,ValueError): summary={}
                if latest[0] in ('failed','partial') and (latest[0]=='failed' or
                        int(summary.get('failed') or 0)>0 or
                        summary.get('coverage',{}).get('incomplete_package_windows')):
                    warnings.append(dict(agency_id=agency,code='unavailable',reason='partial_refresh_failed'))
            else:
                failed=db.execute("SELECT 1 FROM checkpoints WHERE agency_id=? AND status='failed' AND updated_at>=? LIMIT 1",(agency,utc_from_timestamp(now-86400))).fetchone()
                if failed:warnings.append(dict(agency_id=agency,code='unavailable',reason='partial_refresh_failed'))
            for key in sorted(active):
                if key in supported and capabilities.get(supported[key])=='unsupported':
                    warnings.append(dict(agency_id=agency,code='filter_unsupported',filter=key))
        return warnings

    def _public_result(self,row,ps,now,filters=None):
        value=json.loads(row['payload_json'])
        value['agency']['name_fa']=registry.tours_agency(value['agency']['id']).name_fa
        keys=set(row.keys())
        matched=[name for i,(name,_,_) in enumerate(ps) if 'm'+str(i) in keys and row['m'+str(i)]==1]
        unknown=[name for i,(name,_,_) in enumerate(ps) if 'm'+str(i) in keys and row['m'+str(i)] is None]
        value['match']=dict(score=round(len(matched)/len(ps),6) if ps else 1.0,matched=matched,unknown=unknown,relaxed=bool(unknown))
        value['family_id']=row['family_id']
        if value.get('family_title'):value['title']=value['family_title']
        # Trim only elapsed schedules, preserving all remaining owned departures.
        value['dates']=[d for d in value['dates'] if self._date_current(d,now)]
        if value['dates']:value['date']=value['dates'][0]
        if filters and filters.origin_city_id and value['route']['origin_alternatives']:
            alternatives=[a for a in value['route']['origin_alternatives'] if a['city'] and a['city']['id']==filters.origin_city_id]
            if len(alternatives)==1:
                value['route']['origin']=dict(**alternatives[0],ownership='product_fallback')
                value['route']['origin_alternatives']=alternatives
        if self.quotes is None:value['capabilities']['live_quote']=False
        if 'same_title_count' in row.keys():
            value['same_title_count']=row['same_title_count']
            value['same_title_position']=row['same_title_position']
        return value

    @staticmethod
    def _date_current(d,now):
        from travel_crawlers.search_projection import timestamp
        if d.get('kind')=='fixed' and timestamp(d.get('start_datetime')) is not None:
            return timestamp(d['start_datetime'])>now
        boundary=d.get('end') if d.get('kind')=='window' else d.get('start')
        return not boundary or boundary>=time.strftime('%Y-%m-%d',time.gmtime(now))

    def _search(self,filters):
        now=self.clock()
        with closing(self._connect()) as db:
            try:
                version=self._version(db,now);applied=filters.normalized()
                fingerprint=hashlib.sha256(canonical_json(applied).encode()).hexdigest()
                offset=0
                if filters.cursor:
                    try:cursor=json.loads(base64.urlsafe_b64decode(filters.cursor+'='*(-len(filters.cursor)%4)))
                    except (ValueError,TypeError):raise ValueError('Invalid cursor') from None
                    if not isinstance(cursor,dict) or cursor.get('request')!=fingerprint:raise ValueError('Cursor request mismatch')
                    if cursor.get('version')!=version:raise CatalogChanged('Catalog changed; refresh search')
                    offset=cursor.get('offset')
                    if type(offset) is not int or offset<0 or offset>10000000:raise ValueError('Invalid cursor position')
                scope=self._materialized_scope(db,filters,now)
                if scope is not None:
                    return self._search_materialized(db,filters,now,version,fingerprint,offset,scope)
                sql,args,ps=self._select(filters,now)
                # Explicit price sorts keep comparable prices ahead of quote-only
                # offers inside each active-filter match tier, in both directions.
                price_missing='CASE WHEN price_irr IS NULL THEN 1 ELSE 0 END'
                sort={'price_asc':price_missing+',price_irr COLLATE DECIMAL ASC,result_id',
                      'price_desc':price_missing+',price_irr COLLATE DECIMAL DESC,result_id',
                      'departure':'departure_sort IS NULL,departure_sort,result_id',
                      'duration':'nights IS NULL,nights,days IS NULL,days,result_id'}.get(filters.sort)
                counts=db.execute(f'SELECT agency_id,COUNT(DISTINCT family_id) n FROM ({sql}) GROUP BY agency_id',args).fetchall()
                agency_counts={spec.slug:0 for spec in registry.tours_agencies()};agency_counts.update({r['agency_id']:r['n'] for r in counts});total=sum(agency_counts.values())
                if filters.sort=='best':
                    matched='+'.join(f'COALESCE(m{i},0)' for i in range(len(ps))) or 'CAST(0 AS INTEGER)'
                    date_index=next((i for i,(name,_,_) in enumerate(ps) if name=='date'),None)
                    date_priority=f'COALESCE(m{date_index},0)' if date_index is not None else '0'
                    price_priority="(price_irr IS NOT NULL AND price_kind='exact')" if (
                        filters.price_min_irr is not None or filters.price_max_irr is not None) else '0'
                    tier='matched_count,date_priority,price_priority'
                    local_order=('departure_sort IS NULL,departure_sort,checked DESC,result_id' if date_index is not None
                                 else 'checked DESC,departure_sort IS NULL,departure_sort,result_id')
                    local_priority=(f'(-COALESCE(julianday(departure_sort),1000000000))*1000000+COALESCE(checked,0)' if date_index is not None
                                    else f'COALESCE(checked,0)*1000000-COALESCE(julianday(departure_sort),1000000000)')
                    representative=f'({matched})*1e30+({date_priority})*1e28+({price_priority})*1e26+({local_priority})'
                    ranked=f'''WITH matched AS ({sql}),
                        families AS (SELECT matched.*,({matched}) matched_count,{date_priority} date_priority,
                                   {price_priority} price_priority,MAX({representative}) representative_priority,
                                   normalized_title(json_extract(payload_json,'$.title'),tour_id) title_key
                            FROM matched GROUP BY agency_id,family_id),
                        titled AS (SELECT families.*,
                                   ROW_NUMBER() OVER (PARTITION BY {tier},agency_id,title_key ORDER BY {local_order}) same_title_position,
                                   COUNT(*) OVER (PARTITION BY {tier},agency_id,title_key) same_title_count FROM families),
                        agency_rank AS (SELECT titled.*,
                                       ROW_NUMBER() OVER (PARTITION BY {tier},agency_id
                                           ORDER BY same_title_position>1,{local_order}) agency_position,
                                       COUNT(*) OVER (PARTITION BY {tier},agency_id) agency_size FROM titled),
                        fair AS (SELECT agency_rank.*,
                                 MIN(agency_size) OVER (PARTITION BY {tier}) min_agency_size FROM agency_rank)
                        SELECT * FROM fair ORDER BY matched_count DESC,date_priority DESC,price_priority DESC,
                            fair_priority(agency_position,agency_size,min_agency_size),agency_order(agency_id),agency_id,result_id
                        LIMIT ? OFFSET ?'''
                    rows=db.execute(ranked,args+[filters.limit,offset]).fetchall()
                else:
                    # Keep the explicit sort inside each match tier. Otherwise
                    # a cheap unknown-field offer can precede a full match.
                    unknown_count='+'.join(f'(m{i} IS NULL)' for i in range(len(ps))) or 'CAST(0 AS INTEGER)'
                    ranked=f'''WITH matched AS ({sql}),
                        family_ranked AS (SELECT matched.*,({unknown_count}) unknown_count,
                            ROW_NUMBER() OVER (PARTITION BY agency_id,family_id ORDER BY ({unknown_count}) ASC,{sort}) family_position
                            FROM matched)
                        SELECT * FROM family_ranked WHERE family_position=1
                        ORDER BY unknown_count ASC,{sort} LIMIT ? OFFSET ?'''
                    rows=db.execute(ranked,args+[filters.limit,offset]).fetchall()
                # Index/version binding makes an offset cursor stable; client cannot
                # reuse it with changed filters. No bundles are loaded during paging.
                token=base64.urlsafe_b64encode(canonical_json(dict(version=version,request=fingerprint,offset=offset+len(rows))).encode()).decode().rstrip('=') if offset+len(rows)<total else None
                key=(version,fingerprint)
                if key not in self.cache:
                    meta_key=(version,'meta')
                    if not predicates(filters,now) and not filters.agency_ids and meta_key in self.cache:
                        self.cache[key]=self.cache[meta_key]['facets']
                    else:self.cache[key]=self._facets(db,filters,now)
                    self._trim_cache()
                results=[self._public_result(r,ps,now,filters) for r in rows]
                if rows:
                    family_keys=[(r['agency_id'],r['family_id']) for r in rows]
                    family_scope=' OR '.join('(agency_id=? AND family_id=?)' for _ in family_keys)
                    family_sql='SELECT * FROM ('+sql+') WHERE '+family_scope
                    family_args=args+[value for key in family_keys for value in key]
                    card_totals={(r['agency_id'],r['family_id']):r['option_count'] for r in db.execute(
                        '''SELECT agency_id,family_id,COUNT(*) option_count FROM offer_search
                           WHERE qualified=1 AND checked<=? AND checked>=? AND
                             (valid_until IS NULL OR valid_until>?) AND ('''+family_scope+
                        ') GROUP BY agency_id,family_id',
                        [now,now-86400,now,*[value for key in family_keys for value in key]])}
                    summaries={(r['agency_id'],r['family_id']):dict(option_count=card_totals.get((r['agency_id'],r['family_id']),r['option_count']),matched_option_count=r['option_count'],
                        product_count=r['product_count'],hotel_count=r['hotel_count'],stars_min=r['stars_min'],stars_max=r['stars_max'],
                        duration_count=r['duration_count'],price_min_irr=r['price_min_irr'],price_max_irr=r['price_max_irr'])
                        for r in db.execute(f'''SELECT agency_id,family_id,COUNT(*) option_count,COUNT(DISTINCT tour_id) product_count,
                            COUNT(DISTINCT hotel_key) hotel_count,MIN(NULLIF(stars,0)) stars_min,MAX(NULLIF(stars,0)) stars_max,
                            COUNT(DISTINCT COALESCE(CAST(nights AS TEXT),'?')||':'||COALESCE(CAST(days AS TEXT),'?')) duration_count,
                            MIN(price_irr COLLATE DECIMAL) price_min_irr,MAX(price_irr COLLATE DECIMAL) price_max_irr
                            FROM ({family_sql}) GROUP BY agency_id,family_id''',family_args)}
                    date_counts={(r['agency_id'],r['family_id']):dict(date_count=r['n'],date_min=r['date_min'],date_max=r['date_max']) for r in db.execute(f'''SELECT r.agency_id,r.family_id,
                            COUNT(DISTINCT COALESCE(d.kind,'')||':'||COALESCE(d.start,'')||':'||COALESCE(d.end,'')) n,
                            MIN(d.start) date_min,MAX(COALESCE(d.end,d.start)) date_max
                            FROM ({family_sql}) r JOIN offer_search_dates d ON d.result_id=r.result_id
                            GROUP BY r.agency_id,r.family_id''',family_args)}
                    for result in results:
                        family_key=(result['agency']['id'],result['family_id'])
                        summary=summaries.get(family_key,{})
                        summary.update(date_counts.get(family_key,dict(date_count=0,date_min=None,date_max=None)))
                        result['card_id']=result['family_id']
                        result['option_summary']=summary
                        low=summary.get('price_min_irr');high=summary.get('price_max_irr')
                        if low is not None and result.get('family_axes') and 'price' in result['family_axes']:
                            varied=high is not None and high!=low
                            result['price']={**result['price'],'per_person_irr':low,
                                'original':dict(amount=low,currency='IRR'),'components':[],'additional_costs':[],
                                'family_price_from':varied,
                                'kind':('from' if varied else result['price']['kind']) if result['price']['kind']!='indicative' else 'indicative'}
                return dict(results=results,total=total,next_cursor=token,
                            catalog_version=version,agency_counts=agency_counts,facets=self.cache[key],applied=applied,
                            warnings=self._warnings(db,filters,now))
            finally:db.close()

    def _meta(self):
        now=self.clock()
        with closing(self._connect()) as db:
            try:
                version=self._version(db,now);key=(version,'meta')
                if key in self.cache:return self.cache[key]
                filters=SearchFilters();where,args=self._base(filters,now)
                agencies=[]
                for spec in registry.tours_agencies():
                    a=spec.slug
                    row=db.execute('SELECT COUNT(*),MAX(checked),COUNT(DISTINCT tour_id),COUNT(DISTINCT family_id) FROM offer_search o WHERE '+where+' AND agency_id=?',args+[a]).fetchone()
                    refreshed=db.execute('SELECT MAX(checked) FROM offer_search WHERE agency_id=?',(a,)).fetchone()[0]
                    kinds=[r[0] for r in db.execute('SELECT DISTINCT trip_kind FROM offer_search o WHERE '+where+' AND agency_id=? ORDER BY trip_kind',args+[a])]
                    agencies.append(dict(id=a,name_fa=spec.name_fa,trip_kinds=kinds,
                                         capabilities=manifest(a),current_count=row[3],current_offer_count=row[0],current_tour_count=row[2],last_refreshed_at=utc_from_timestamp(refreshed),
                                         stale=refreshed is None or not 0<=now-refreshed<=86400))
                scope=self._materialized_scope(db,filters,now)
                result=dict(agencies=agencies,facets=self._materialized_facets(db,scope) if scope else self._facets(db,filters,now),generated_at=utc(),catalog_version=version,
                            warnings=self._warnings(db,filters,now))
                self.cache[key]=result
                self._trim_cache()
                return result
            finally:db.close()

    def _places(self,query,limit,include_empty):
        if len(query)>200 or not 1<=limit<=50:raise ValueError('Invalid place query')
        q=text_key(query);now=self.clock()
        with closing(self._connect()) as db:
            try:
                where,args=self._base(SearchFilters(),now)
                visible_places=self._visible_place_ids(db,now,where,args)
                counts={r['value']:r['n'] for r in db.execute('''SELECT v.value,COUNT(DISTINCT o.agency_id||X'1F'||o.family_id) n FROM offer_search o JOIN offer_search_values v
                     ON v.result_id=o.result_id WHERE '''+where+" AND v.facet IN ('destinations','origin_cities') GROUP BY v.value",args)}
                items=[]
                for p in places.PLACES:
                    if p['id'] not in visible_places:continue
                    if not include_empty and not counts.get(p['id']):continue
                    if q and not any(q in text_key(v) for v in [p['name_fa'],p.get('name_en') or '',*p.get('aliases',[])]):continue
                    items.append(dict(id=p['id'],kind=p['kind'],name_fa=p['name_fa'],
                                      parent_name_fa=place_parent_name_fa(p),count=counts.get(p['id'],0)))
                items.sort(key=lambda p:(text_key(p['name_fa'])!=q,-p['count'],p['name_fa'],p['id']))
                return dict(items=items[:limit],catalog_version=self._version(db,now))
            finally:db.close()

    def _detail(self,tour_id,filters):
        from travel_crawlers.miniapp import public_data,source_link
        now=self.clock()
        if len(tour_id)>200:raise ValueError('Invalid tour')
        with closing(self._connect()) as db:
            try:
                base,args=self._base(SearchFilters(origin_city_id=filters.origin_city_id,agency_ids=filters.agency_ids),now)
                base+=' AND o.tour_id=?';args.append(tour_id)
                # A requested origin restricts detail to its owned offers as search does.
                if filters.origin_city_id:
                    _,expression,params=predicates(SearchFilters(origin_city_id=filters.origin_city_id),now)[0]
                    base+=' AND ('+expression+')'+('=1' if filters.match_mode=='strict' else ' IS NOT 0');args+=params
                detail_ps=predicates(filters,now)
                detail_select='o.*'+''.join(',('+sql+') AS m'+str(i) for i,(_,sql,_) in enumerate(detail_ps))
                detail_args=[v for _,_,values in detail_ps for v in values]
                rows=db.execute('SELECT '+detail_select+' FROM offer_search o WHERE '+base+' ORDER BY result_id',detail_args+args).fetchall()
                if not rows:return None
                ids={r['result_id'] for r in rows}
                if filters.offer_id and filters.offer_id not in ids:raise ValueError('Offer not current for this tour/origin')
                sql,qs,ps=self._select(filters,now)
                matches={r['result_id']:r for r in db.execute('SELECT * FROM ('+sql+') WHERE tour_id=?',qs+[tour_id])}
                # Only this bundle is read on detail; no raw sources leave the response.
                row=db.execute('SELECT bundle_json FROM products WHERE id=?',(tour_id,)).fetchone()
                from travel_crawlers.domain import NormalizedTourBundle
                bundle=NormalizedTourBundle.model_validate_json(row[0])
                selected=filters.offer_id or next(iter(matches),rows[0]['result_id'])
                selected_row=next((r for r in rows if r['result_id']==selected),rows[0])
                family_id=selected_row['family_id']
                family_base,family_args=self._base(SearchFilters(agency_ids=filters.agency_ids,
                    origin_city_id=filters.origin_city_id),now)
                family_base+=' AND o.agency_id=? AND o.family_id=?';family_args.extend([selected_row['agency_id'],family_id])
                if filters.origin_city_id:
                    _,expression,params=predicates(SearchFilters(origin_city_id=filters.origin_city_id),now)[0]
                    family_base+=' AND ('+expression+')'+('=1' if filters.match_mode=='strict' else ' IS NOT 0')
                    family_args+=params
                from travel_crawlers.search_projection import jalali
                option_dates=[dict(kind=r['kind'],start=r['start'],end=r['end'],start_jalali=jalali(r['start']),
                    end_jalali=jalali(r['end'])) for r in db.execute(f'''SELECT d.kind,d.start,d.end
                        FROM offer_search o JOIN offer_search_dates d ON d.result_id=o.result_id
                        WHERE {family_base} AND (d.valid_until IS NULL OR d.valid_until>?)
                        GROUP BY d.kind,d.start,d.end ORDER BY d.start IS NULL,d.start,d.end''',family_args+[now])]
                selected_payload=json.loads(selected_row['payload_json'])
                option_date=filters.option_date or next((d.get('start') for d in selected_payload.get('dates',[])
                    if d.get('start')),None)
                family_options=[];family_option_total=0
                if option_date:
                    option_where=family_base+''' AND EXISTS(SELECT 1 FROM offer_search_dates od
                        WHERE od.result_id=o.result_id AND od.start=? AND (od.valid_until IS NULL OR od.valid_until>?))'''
                    option_args=family_args+[option_date,now]
                    detail_ps=predicates(filters,now)
                    option_select='o.*'+''.join(',('+predicate+') AS m'+str(i)
                        for i,(_,predicate,_) in enumerate(detail_ps))
                    predicate_args=[v for _,_,values in detail_ps for v in values]
                    family_option_total=db.execute('SELECT COUNT(*) FROM offer_search o WHERE '+option_where,option_args).fetchone()[0]
                    option_rows=db.execute('SELECT '+option_select+' FROM offer_search o WHERE '+option_where+
                        ' ORDER BY price_irr IS NULL,price_irr COLLATE DECIMAL,result_id LIMIT 20',predicate_args+option_args).fetchall()
                    family_options=[self._public_result(r,detail_ps,now,filters) for r in option_rows]
                offers=[dict(self._public_result(r,detail_ps,now,filters),matches_filters=r['result_id'] in matches) for r in rows]
                owned=[o for o in bundle.offers if o.id in ids]
                if bundle.product.extra_attributes.get('search_grouping')=='product_options':
                    from travel_crawlers.search_projection import offer_fact
                    projected={value['offer_id']:value for value in offers};grouped=[];grouped_owned=[]
                    for offer in bundle.offers:
                        value,_,_,extra=offer_fact(bundle,offer)
                        if not extra['qualified']:continue
                        value['agency']['name_fa']=registry.tours_agency(value['agency']['id']).name_fa
                        value['dates']=[d for d in value['dates'] if self._date_current(d,now)]
                        if value['dates']:value['date']=value['dates'][0]
                        prior=projected.get(offer.id)
                        value['match']=prior['match'] if prior else dict(score=0.0,matched=[],unknown=[],relaxed=False)
                        value['matches_filters']=bool(prior and prior['matches_filters'])
                        if self.quotes is None:value['capabilities']['live_quote']=False
                        grouped.append(value);grouped_owned.append(offer)
                    offers,owned=grouped,grouped_owned
                    if selected not in {value['offer_id'] for value in offers}:selected=offers[0]['offer_id']
                descriptor={'supported':False,'origins':[],'reason':'agency_unsupported'}
                if bundle.agency.id=='tahagasht' and self.quotes is not None and any(o['capabilities']['live_quote'] for o in offers):
                    try:
                        descriptor=self.quotes.describe(tour_id)
                    except (OSError,sqlite3.Error):
                        descriptor={'supported':False,'origins':[],'reason':'quote_configuration_unavailable'}
                for value in offers:
                    offer=next((o for o in owned if o.id==value['offer_id']),None)
                    if offer is None:
                        value['quote_inputs']=dict(supported=False,origins=[],reason='cached_family_alternative')
                        value['capabilities']['live_quote']=False
                        continue
                    value['quote_inputs']=quote_inputs(bundle,offer,value,descriptor)
                    value['capabilities']['live_quote']=value['quote_inputs']['supported']
                offers,representatives=consolidate_detail_offers(bundle,offers)
                selected=representatives[selected]
                # Alternatives may belong to another dated product in the
                # family, so append them after bundle-owned consolidation.
                # Flight alternatives are option-scoped: keep only the
                # selected departure date and accommodation so the detail
                # payload stays bounded and the picker remains responsive.
                alt_where=family_base+" AND json_extract(o.payload_json,'$.flight_price') IS NOT NULL"
                alt_args=list(family_args)
                if option_date:
                    alt_where+=' AND EXISTS (SELECT 1 FROM offer_search_dates ad WHERE ad.result_id=o.result_id AND ad.start=? AND (ad.valid_until IS NULL OR ad.valid_until>?))'
                    alt_args.extend([option_date,now])
                if selected_row['accommodation_key']:
                    alt_where+=' AND o.accommodation_key=?';alt_args.append(selected_row['accommodation_key'])
                alternative_rows=db.execute('SELECT * FROM offer_search o WHERE '+alt_where,alt_args).fetchall()
                existing={value['offer_id'] for value in offers}
                for alt in alternative_rows:
                    if alt['result_id'] in existing:continue
                    value=self._public_result(alt,detail_ps,now,filters)
                    value['matches_filters']=False
                    value['quote_inputs']=dict(supported=False,origins=[],reason='cached_family_alternative')
                    value['capabilities']['live_quote']=False
                    offers.append(value)
                from travel_crawlers.service import offer_departures,effective_origins
                accommodation_ids={o.accommodation_option_id for o in owned}
                transport_ids={o.transport_option_id for o in owned};variant_ids={o.variant_id for o in owned}
                stays=[a for a in bundle.accommodation_options if a.id in accommodation_ids];hotel_ids={s.hotel_id for a in stays for s in a.stay_items}
                product=public_data(bundle.product);product['origin_options']=public_data(effective_origins(bundle.product,owned))
                if filters.origin_city_id:
                    from importlib import import_module
                    adapter=import_module(registry.tours_agency(bundle.agency.id).search_adapter)
                    origins=effective_origins(bundle.product,owned)
                    origins=[l for l in origins if (p:=places.city(l) or adapter.origin_city(l)) is None or p['id']==filters.origin_city_id]
                    product['origin_options']=public_data(origins)
                link,kind=source_link(bundle)
                dep_ids={d['id'] for offer in offers for d in offer['dates']}
                return dict(product=product,agency=offers[0]['agency'],offers=offers,published_offers=public_data(owned),
                            preselected_offer_id=selected,matching_offer_ids=sorted(matches),
                            departures=public_data([d for d in offer_departures(bundle,owned) if d.id in dep_ids]),
                            itinerary_days=public_data(bundle.product.itinerary),services=public_data(bundle.product.services),
                            hotels=public_data([h for h in bundle.hotels if h.id in hotel_ids]),accommodation_options=public_data(stays),
                            variants=public_data([v for v in bundle.variants if v.id in variant_ids]),
                            transport_options=public_data([t for t in bundle.transport_options if t.id in transport_ids]),
                            capabilities=dict(live_quote=any(o['capabilities']['live_quote'] for o in offers)),
                            family_id=family_id,family_axes=selected_payload.get('family_axes',[]),option_date=option_date,option_dates=option_dates,
                            family_options=family_options,family_option_total=family_option_total,
                            family_options_truncated=family_option_total>len(family_options),
                            source_url=link,source_link=dict(url=link,kind=kind),requires_confirmation=True,
                            catalog_version=self._version(db,now))
            finally:db.close()

    def _options(self,tour_id,filters):
        """Query one sellable card without deserializing its product bundles."""
        now=self.clock()
        if len(tour_id)>200:raise ValueError('Invalid tour')
        with closing(self._connect()) as db:
            version=self._version(db,now)
            locate,locate_args=self._base(SearchFilters(agency_ids=filters.agency_ids),now)
            locate+=' AND o.tour_id=?';locate_args.append(tour_id)
            if filters.offer_id:
                locate+=' AND o.result_id=?';locate_args.append(filters.offer_id)
            selected=db.execute('SELECT * FROM offer_search o WHERE '+locate+' ORDER BY result_id LIMIT 1',locate_args).fetchone()
            if not selected:return None
            search_values=filters.model_dump(mode='python',exclude={
                'offer_id','direction','option_date','accommodation_key','hotel_query','option_sort','option_cursor'})
            search_values['cursor']=None;search_values['limit']=20
            search=SearchFilters.model_validate(search_values)
            ps=predicates(search,now)
            predicate_args=[v for _,_,values in ps for v in values]
            card_where,base_args=self._base(search,now)
            card_where+=' AND o.agency_id=? AND o.family_id=?'
            match=' AND '.join('('+predicate+')'+('=1' if search.match_mode=='strict' or name=='destination' else ' IS NOT 0')
                               for name,predicate,_ in ps)
            if match:card_where+=' AND '+match
            card_args=base_args+[selected['agency_id'],selected['family_id']]+predicate_args
            card_sql='SELECT o.* FROM offer_search o WHERE '+card_where
            normalized=filters.model_dump(mode='json',exclude={'cursor','option_cursor'})
            normalized['hotel_query']=text_key(filters.hotel_query) or None
            fingerprint=hashlib.sha256(canonical_json(dict(card=selected['family_id'],filters=normalized)).encode()).hexdigest()
            offset=0
            if filters.option_cursor:
                try:cursor=json.loads(base64.urlsafe_b64decode(filters.option_cursor+'='*(-len(filters.option_cursor)%4)))
                except (ValueError,TypeError):raise ValueError('Invalid cursor') from None
                if not isinstance(cursor,dict) or cursor.get('request')!=fingerprint:raise ValueError('Cursor request mismatch')
                if cursor.get('version')!=version:raise CatalogChanged('Catalog changed; refresh options')
                offset=cursor.get('offset')
                if type(offset) is not int or offset<0 or offset>1000000:raise ValueError('Invalid cursor position')

            selected_payload=json.loads(selected['payload_json'])
            option_stable=not (search.query or search.origin_city_id or search.date_from or search.date_to or
                search.duration_buckets or search.nights_min is not None or search.nights_max is not None or
                search.trip_kinds or search.transport_modes or search.meal_plans or search.stars_min is not None or
                search.price_min_irr is not None or search.price_max_irr is not None or search.availability)
            materialized_dirty=db.execute(
                "SELECT 1 FROM catalog_meta WHERE key='search_materialized_dirty'"
            ).fetchone()
            # Family option axes are already materialized by route/date.  Keep
            # date selection on this indexed path even when the enclosing
            # search carried a date predicate; otherwise the fallback query is
            # scoped to the initially selected tour_id and hides other dated
            # products in the same family.
            fast_options=bool(selected_payload.get('family_axes')) and not materialized_dirty
            if fast_options and search.destination_ids:
                fast_options=len(search.destination_ids)==1 and bool(db.execute('''SELECT 1 FROM offer_search_cards
                    WHERE scope_type='destination' AND scope_value=? AND agency_id=? AND family_id=?''',
                    (search.destination_ids[0],selected['agency_id'],selected['family_id'])).fetchone())
            if fast_options:
                option_where=['x.agency_id=?','x.family_id=?','x.qualified=1','x.checked<=?','x.checked>=?',
                              '(x.valid_until IS NULL OR x.valid_until>?)']
                option_args=[selected['agency_id'],selected['family_id'],now,now-86400,now]
                if filters.direction=='hotel_first' and filters.accommodation_key:
                    date_where=[*option_where,'x.start IS NOT NULL','x.accommodation_key=?'];date_args=[*option_args,filters.accommodation_key]
                    date_rows=db.execute(f'''WITH scoped AS (
                            SELECT x.*,COUNT(*) OVER(PARTITION BY x.kind,x.start,x.end) option_count,
                                ROW_NUMBER() OVER(PARTITION BY x.kind,x.start,x.end
                                    ORDER BY x.price_sort IS NULL,x.price_sort,x.result_id) position
                            FROM offer_search_options x WHERE {' AND '.join(date_where)})
                        SELECT kind,start,end,option_count,price_irr AS price_min_irr,result_id FROM scoped
                        WHERE position=1 ORDER BY start,end''',date_args).fetchall()
                else:
                    date_rows=db.execute('''SELECT kind,start,NULLIF(end,'') AS end,option_count,price_irr AS price_min_irr,result_id
                        FROM offer_search_option_dates WHERE agency_id=? AND family_id=? ORDER BY start,end''',
                        (selected['agency_id'],selected['family_id'])).fetchall()
            else:
                date_conditions=['(d.valid_until IS NULL OR d.valid_until>?)','d.start IS NOT NULL'];date_args=[now]
                if filters.direction=='hotel_first' and filters.accommodation_key:
                    date_conditions.append('r.accommodation_key=?');date_args.append(filters.accommodation_key)
                date_rows=db.execute(f'''WITH distinct_options AS (
                        SELECT DISTINCT d.kind,d.start,d.end,r.result_id,r.price_irr,r.price_sort
                        FROM ({card_sql}) r JOIN offer_search_dates d ON d.result_id=r.result_id
                        WHERE {' AND '.join(date_conditions)}
                    ), ranked AS (
                        SELECT distinct_options.*,
                            COUNT(*) OVER(PARTITION BY kind,start,end) option_count,
                            ROW_NUMBER() OVER(PARTITION BY kind,start,end
                                ORDER BY price_sort IS NULL,price_sort,result_id) position
                        FROM distinct_options)
                    SELECT kind,start,end,option_count,price_irr AS price_min_irr,result_id
                    FROM ranked WHERE position=1 ORDER BY start,end''',
                    card_args+date_args).fetchall()
            from travel_crawlers.search_projection import jalali
            representative_ids=[r['result_id'] for r in date_rows]
            representative_prices={}
            if representative_ids:
                marks=','.join('?' for _ in representative_ids)
                for row in db.execute(f'SELECT result_id,payload_json FROM offer_search WHERE result_id IN ({marks})',
                                      representative_ids):
                    representative_prices[row['result_id']]=json.loads(row['payload_json']).get('price')
            dates=[dict(kind=r['kind'],start=r['start'],end=r['end'],start_jalali=jalali(r['start']),
                        option_count=r['option_count'],price_min_irr=r['price_min_irr'],
                        price=representative_prices.get(r['result_id'])) for r in date_rows]
            option_date=filters.option_date
            if not option_date and filters.direction=='date_first':
                option_date=next((d['start'] for d in dates),None)

            if fast_options:
                group_where=['x.agency_id=?','x.family_id=?','x.start_scope=?'];group_args=[selected['agency_id'],selected['family_id'],option_date or '']
                if filters.hotel_query:group_where.append('instr(x.hotel_name_key,?)>0');group_args.append(text_key(filters.hotel_query))
                native_order={'price':'price_sort IS NULL,price_sort,hotel_name_key',
                              'stars':'stars IS NULL,stars DESC,hotel_name_key',
                              'name':'hotel_name_key,price_sort IS NULL,price_sort'}[filters.option_sort]
                total=db.execute(f'''SELECT COUNT(*) FROM offer_search_option_axes x
                    WHERE {' AND '.join(group_where)}''',group_args).fetchone()[0]
                groups=db.execute(f'''SELECT accommodation_key,hotel_key,hotel_name_key,stars,board_key,compatible_offer_count,
                        price_irr AS price_min_irr,result_id,price_sort FROM offer_search_option_axes x WHERE {' AND '.join(group_where)}
                    ORDER BY {native_order} LIMIT ? OFFSET ?''',group_args+[filters.limit,offset]).fetchall()
                facet_groups=db.execute(f'''SELECT x.stars,x.board_key,COUNT(*) n
                    FROM offer_search_option_axes x WHERE {' AND '.join(group_where)} GROUP BY x.stars,x.board_key''',group_args).fetchall()
            else:
                scope=[];scope_args=[]
                if option_date:
                    scope.append('EXISTS(SELECT 1 FROM offer_search_dates od WHERE od.result_id=r.result_id AND od.start=? AND (od.valid_until IS NULL OR od.valid_until>?))')
                    scope_args += [option_date,now]
                if filters.hotel_query:
                    scope.append('instr(r.hotel_name_key,?)>0');scope_args.append(text_key(filters.hotel_query))
                scope.append('r.accommodation_key IS NOT NULL')
                where=' AND '.join(scope)
                scoped_args=card_args+scope_args
                groups=db.execute(f'''SELECT r.accommodation_key,r.hotel_key,r.hotel_name_key,r.stars,r.board_key,
                        COUNT(*) compatible_offer_count,MIN(r.price_irr COLLATE DECIMAL) price_min_irr
                    FROM ({card_sql}) r WHERE {where}
                    GROUP BY r.accommodation_key,r.hotel_key,r.hotel_name_key,r.stars,r.board_key''',scoped_args).fetchall()
            if fast_options:
                page_groups=groups
            elif filters.option_sort=='price':
                group_key=lambda r:(r['price_min_irr'] is None,
                    Decimal(r['price_min_irr']) if r['price_min_irr'] is not None else Decimal(0),r['hotel_name_key'] or '')
            elif filters.option_sort=='stars':
                group_key=lambda r:(r['stars'] is None,-(r['stars'] or 0),r['hotel_name_key'] or '')
            else:
                group_key=lambda r:(r['hotel_name_key'] or '',r['price_min_irr'] is None,
                    Decimal(r['price_min_irr']) if r['price_min_irr'] is not None else Decimal(0))
            if not fast_options:
                groups=sorted(groups,key=group_key);total=len(groups)
                page_groups=groups[offset:offset+filters.limit]
            page_keys=[r['accommodation_key'] for r in page_groups]
            rows=[]
            if fast_options and page_groups:
                result_ids=[r['result_id'] for r in page_groups]
                marks=','.join('?' for _ in result_ids)
                fetched=db.execute(f'SELECT * FROM offer_search WHERE result_id IN ({marks})',result_ids).fetchall()
                by_id={r['result_id']:r for r in fetched};rows=[by_id[r['result_id']] for r in page_groups]
            elif page_keys:
                placeholders=','.join('?' for _ in page_keys)
                ranked_order='price_irr IS NULL,price_irr COLLATE DECIMAL,result_id'
                rows=db.execute(f'''WITH scoped AS (
                        SELECT r.* FROM ({card_sql}) r WHERE {where} AND r.accommodation_key IN ({placeholders})
                    ), ranked AS (
                        SELECT scoped.*,ROW_NUMBER() OVER(PARTITION BY accommodation_key ORDER BY {ranked_order}) option_position
                        FROM scoped)
                    SELECT * FROM ranked WHERE option_position=1''',scoped_args+page_keys).fetchall()
                rows_by_key={r['accommodation_key']:r for r in rows}
                rows=[rows_by_key[k] for k in page_keys if k in rows_by_key]
            counts={r['accommodation_key']:r['compatible_offer_count'] for r in page_groups}
            accommodations=[];offers=[]
            for row in rows:
                value=self._public_result(row,ps,now,search)
                item=dict(value.get('accommodation') or {},offer_id=value['offer_id'],tour_id=value['tour_id'],
                          price=value['price'],availability=value['availability'],transport_modes=value['transport_modes'],
                          compatible_offer_count=counts[row['accommodation_key']],source_url=value['source_url'])
                accommodations.append(item);offers.append(value)
            selected_offer=None
            if filters.accommodation_key:
                if fast_options:
                    chosen_where=[*option_where,'x.accommodation_key=?'];chosen_args=[*option_args,filters.accommodation_key]
                    if option_date:chosen_where.append('x.start=?');chosen_args.append(option_date)
                    chosen_id=db.execute(f'''SELECT x.result_id FROM offer_search_options x WHERE {' AND '.join(chosen_where)}
                        ORDER BY x.price_sort IS NULL,x.price_sort,x.result_id LIMIT 1''',chosen_args).fetchone()
                    chosen=db.execute('SELECT * FROM offer_search WHERE result_id=?',(chosen_id[0],)).fetchone() if chosen_id else None
                else:
                    chosen_conditions=['r.accommodation_key=?'];chosen_args=[filters.accommodation_key]
                    if option_date:
                        chosen_conditions.append('EXISTS(SELECT 1 FROM offer_search_dates cd WHERE cd.result_id=r.result_id AND cd.start=? AND (cd.valid_until IS NULL OR cd.valid_until>?))')
                        chosen_args += [option_date,now]
                    chosen=db.execute(f'''SELECT * FROM ({card_sql}) r WHERE {' AND '.join(chosen_conditions)}
                        ORDER BY price_irr IS NULL,price_irr COLLATE DECIMAL,result_id LIMIT 1''',card_args+chosen_args).fetchone()
                if chosen:selected_offer=self._public_result(chosen,ps,now,search)
            party_pricing=dict(supported=False,reason='select_date',date=option_date,capacity=None,
                price_kind=None,observed_at=None,lines=[])
            if option_date:
                party_accommodation=filters.accommodation_key or selected['accommodation_key']
                if fast_options:
                    party_where=[*option_where,'x.start=?'];party_args=[*option_args,option_date]
                    if party_accommodation:party_where.append('x.accommodation_key=?');party_args.append(party_accommodation)
                    party_rows=db.execute(f'''SELECT o.payload_json FROM offer_search_options x
                        JOIN offer_search o ON o.result_id=x.result_id WHERE {' AND '.join(party_where)}
                        GROUP BY x.result_id ORDER BY x.result_id LIMIT 101''',party_args).fetchall()
                else:
                    party_base,party_args=self._base(SearchFilters(agency_ids=[selected['agency_id']]),now)
                    party_base+=' AND o.agency_id=? AND o.family_id=? AND EXISTS(SELECT 1 FROM offer_search_dates pd WHERE pd.result_id=o.result_id AND pd.start=? AND (pd.valid_until IS NULL OR pd.valid_until>?))'
                    party_args += [selected['agency_id'],selected['family_id'],option_date,now]
                    if party_accommodation:party_base+=' AND o.accommodation_key=?';party_args.append(party_accommodation)
                    party_rows=db.execute('SELECT payload_json FROM offer_search o WHERE '+party_base+
                        ' ORDER BY result_id LIMIT 101',party_args).fetchall()
                lines=[];capacities=set();kinds=set();observed=[];seen=set()
                for party_row in party_rows[:100]:
                    payload=json.loads(party_row['payload_json'])
                    capacity=payload.get('availability',{}).get('remaining_capacity')
                    if isinstance(capacity,int) and capacity>0:capacities.add(capacity)
                    kind=payload.get('price',{}).get('kind')
                    if kind:kinds.add(kind)
                    stamp=payload.get('price',{}).get('observed_at')
                    if stamp:observed.append(stamp)
                    for line in payload.get('party_price_lines') or []:
                        identity=canonical_json({k:v for k,v in line.items() if k!='id'})
                        if identity in seen:continue
                        seen.add(identity);lines.append(line)
                lines.sort(key=lambda line:(line.get('quantity_constraints',{}).get('source_position') is None,
                    line.get('quantity_constraints',{}).get('source_position') or 0,line.get('label') or '',line.get('id') or ''))
                fixed=next((line.get('quantity_constraints',{}).get('fixed_count') for line in lines
                    if line.get('quantity_constraints',{}).get('fixed_count')),None)
                reason=('too_many_price_rows' if len(party_rows)>100 else 'fixed_party' if fixed else
                    'adult_price_missing' if lines and not any(line.get('traveler_category')=='adult' for line in lines) else
                    None if lines else 'no_per_traveler_prices')
                party_pricing=dict(supported=reason is None,reason=reason,date=option_date,
                    accommodation_key=party_accommodation,capacity=next(iter(capacities)) if len(capacities)==1 else None,
                    price_kind=next(iter(kinds)) if len(kinds)==1 else 'unknown',observed_at=min(observed) if observed else None,
                    fixed_count=fixed,lines=lines)
            star_counts={};meal_counts={}
            for group in (facet_groups if fast_options else groups):
                weight=group['n'] if fast_options else 1
                if group['stars'] is not None:
                    key=str(group['stars']);star_counts[key]=star_counts.get(key,0)+weight
                for meal in filter(None,(group['board_key'] or '').split('|')):
                    meal_counts[meal]=meal_counts.get(meal,0)+weight
            stars=[dict(id=key,count=value) for key,value in sorted(star_counts.items(),key=lambda item:float(item[0]))]
            meal_plans=[dict(id=key,count=value) for key,value in sorted(meal_counts.items())]
            token=base64.urlsafe_b64encode(canonical_json(dict(version=version,request=fingerprint,
                offset=offset+len(rows))).encode()).decode().rstrip('=') if offset+len(rows)<total else None
            response=dict(card_id=selected['family_id'],tour_id=tour_id,direction=filters.direction,
                selected_date=option_date,selected_accommodation_key=filters.accommodation_key,
                dates=dates,accommodations=accommodations,offers=offers,selected_offer=selected_offer,total=total,next_cursor=token,
                facets=dict(stars=stars,meal_plans=meal_plans),party_pricing=party_pricing,
                catalog_version=version,applied=normalized)
            # Defensive serialized ceiling; normal 20-row pages are far smaller.
            while len(canonical_json(response).encode())>256*1024 and accommodations:
                accommodations.pop();offers.pop();response['next_cursor']=token or 'truncated'
            response['payload_bytes']=len(canonical_json(response).encode())
            return response

    def _trim_cache(self):
        # Cache is limited by both entry count and serialized retained size.
        while self.cache and (len(self.cache)>32 or sum(len(canonical_json(v).encode()) for v in self.cache.values())>4*1024*1024):
            self.cache.popitem(last=False)

    async def _run(self,fn,*args):
        if self.pending >= 16:
            raise SearchBusy('Search queue full')
        self.pending += 1
        try:
            async with self.lock:
                task = asyncio.create_task(asyncio.to_thread(fn,*args))
                try:
                    return await asyncio.shield(task)
                except asyncio.CancelledError:
                    # Keep the worker slot until its SQLite operation exits.
                    await task
                    raise
        finally:
            self.pending -= 1

    async def search(self,filters):return await self._run(self._search,filters)
    async def meta(self):return await self._run(self._meta)
    async def places(self,query='',limit=10,include_empty=False):return await self._run(self._places,query,limit,include_empty)
    async def detail(self,tour_id,filters):return await self._run(self._detail,tour_id,filters)
    async def options(self,tour_id,filters):return await self._run(self._options,tour_id,filters)


def utc_from_timestamp(value):
    from datetime import datetime,timezone
    return datetime.fromtimestamp(value,timezone.utc).isoformat() if value is not None else None


def quote_inputs(bundle,offer,value,descriptor):
    """Whitelist public quote controls; preserve owned origin and live/static ids."""
    from travel_crawlers.domain import Location
    from travel_crawlers.service import offer_origins
    from travel_crawlers.miniapp import exact_location_matches
    owned=offer_origins(offer,bundle.product)
    origins=[]
    for raw in descriptor.get('origins',[])[:50]:
        source=Location.model_validate(raw)
        if not any((l.code==source.code if l.code else exact_location_matches(source,l.city or l.name or ''))
                   and (not l.country_code or l.country_code==source.country_code) for l in owned):
            continue
        # A product fallback may have been narrowed by the requested origin.
        city=value['route']['origin']['city']
        if city and (p:=places.city(source)) and p['id']!=city['id']:
            continue
        origins.append(source.model_dump(mode='json',exclude_none=True))
    supported=bool(value['capabilities']['live_quote'] and descriptor.get('supported') and origins)
    if not supported:
        return dict(supported=False,origins=[],reason=descriptor.get('reason') or 'no_owned_online_origin')
    return dict(supported=True,origins=origins,request_defaults=dict(agency_id=bundle.agency.id,tour_id=bundle.product.id,
                origin=origins[0] if len(origins)==1 else None,nationality='IR',requested_currency='IRR'),
                required=['origin','start_date','end_date','party'],
                constraints=dict(max_rooms=3,max_travelers=9,adults_per_room_min=1,adults_per_room_max=4,
                    children_per_room_max=3,adult_age_min=12,child_age_min=3,child_age_max=11,infant_age_min=1,infant_age_max=2,
                    nights_min=1,nights_max=30,departure_after='today_utc',departure_within_days=365,cabin='Economy'),
                selection_fields=dict(accommodation_option_id='live_quote.hotels[].id',transport_option_id='live_quote.flights[].id'),
                unsupported_fields=['offer_id','variant_id','residency'])

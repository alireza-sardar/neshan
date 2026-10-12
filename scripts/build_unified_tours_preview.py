"""Build a bounded, public-facts-only v2 preview fixture from the local catalog."""
import argparse
import copy
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import jdatetime
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.domain import NormalizedTourBundle
from travel_crawlers.miniapp import current_bundle
from travel_crawlers.normalization import text_key
from travel_crawlers.service import offer_expired


def public_url(value):
    if not value:
        return None
    try:
        u = urlsplit(value)
        if u.scheme not in ('http', 'https') or not u.hostname or u.username or u.password:
            return None
        public = [(k, v) for k, v in parse_qsl(u.query) if k in ('id', 'type', 'loc') and v.isdigit()]
        return urlunsplit((u.scheme, u.hostname, u.path, urlencode(public), ''))
    except ValueError:
        return None


def place_lookup(places):
    by_name = {}
    for place in places:
        if place.get('kind') != 'city':
            continue
        for label in (place.get('name_fa'), place.get('name_en'), *(place.get('aliases') or [])):
            if label:
                by_name.setdefault(text_key(label), set()).add(place['id'])
    return by_name


def resolved_city(location, by_name, places_by_id):
    if not location or not location.city:
        return None
    ids = by_name.get(text_key(location.city), set())
    if len(ids) != 1:
        return None
    p = places_by_id[next(iter(ids))]
    return {'id': p['id'], 'name_fa': p['name_fa']}


def jalali(date):
    if not date or not date.iso_date:
        return None
    d = datetime.fromisoformat(date.iso_date).date()
    j = jdatetime.date.fromgregorian(date=d)
    names = ('فروردین','اردیبهشت','خرداد','تیر','مرداد','شهریور','مهر','آبان','آذر','دی','بهمن','اسفند')
    return {'y': j.year, 'm': j.month, 'd': j.day, 'month_name': names[j.month-1]}


def offer_price(offer):
    candidates = []
    for line in offer.price_lines:
        if line.traveler_category not in ('adult', 'unspecified') or line.charge_basis != 'per_person':
            continue
        if line.room_occupancy not in (None, 2):
            continue
        parts = [c for c in line.components if c.amount_status == 'known' and c.amount_decimal and c.currency_code and c.mandatory is not False]
        if len(parts) == 1:
            candidates.append(parts[0])
    part = candidates[0] if candidates else None
    kind = offer.price_kind if offer.price_kind in ('exact','from','indicative','quote_required') else 'quote_required'
    original = {'amount': part.amount_decimal, 'currency': part.currency_code} if part else None
    comparable = part.amount_decimal if part and part.currency_code == 'IRR' and offer.price_completeness == 'complete' else None
    # Foreign currency and partial package components never become a comparable IRR total.
    if part and part.currency_code == 'IRR' and offer.price_completeness == 'partial':
        comparable = part.amount_decimal  # evidenced base only, kind remains indicative/from
    return {'kind': kind, 'per_person_irr': comparable, 'original': original, 'basis': 'per_person' if part else 'unknown'}


def duration_data(value):
    if value.flexible and value.nights is None and value.days is None:
        bucket = 'flexible'
    elif value.nights == 0 and value.days == 1:
        bucket = 'day_trip'
    elif value.nights is not None:
        bucket = '1_3_nights' if value.nights <= 3 else '4_7_nights' if value.nights <= 7 else '8_plus_nights'
    else:
        bucket = None
    return {'nights': value.nights, 'days': value.days, 'flexible': bool(value.flexible), 'bucket': bucket}


def make_result(bundle, offer, by_name, places_by_id):
    p = bundle.product
    dep_by_id = {d.id:d for d in bundle.departures}
    deps = [dep_by_id[i] for i in offer.departure_ids if i in dep_by_id]
    if not deps and offer.departure_scope == 'all':
        deps = bundle.departures
    fixed = next((d for d in deps if d.start and d.start.iso_date), None)
    window = next((d for d in deps if d.start_window or d.end_window), None)
    if fixed:
        date = {'kind':'fixed','start':fixed.start.iso_date,'end':fixed.end.iso_date if fixed.end else None,'start_jalali':jalali(fixed.start)}
    elif window:
        start = window.start_window[0] if window.start_window else None
        end = window.end_window[-1] if window.end_window else None
        date = {'kind':'window','start':start.iso_date if start else None,'end':end.iso_date if end else None,'start_jalali':jalali(start)}
    else:
        date = {'kind':'on_request','start':None,'end':None,'start_jalali':None}
    origin = offer.origin or (p.origin_options[0] if len(p.origin_options) == 1 else None)
    city = resolved_city(origin,by_name,places_by_id)
    meeting = origin.address or origin.name if origin and not city else None
    stops = []
    for loc in p.destination_stops:
        if not loc.name and not loc.city:
            continue
        resolved = resolved_city(loc,by_name,places_by_id)
        stops.append({'id': resolved['id'] if resolved else None, 'name_fa':loc.name or loc.city, 'resolved':bool(resolved)})
    transport = next((t for t in bundle.transport_options if t.id == offer.transport_option_id), None)
    modes = list(dict.fromkeys(s.mode for s in transport.segments if s.mode not in ('unknown','other'))) if transport else []
    accommodation = next((a for a in bundle.accommodation_options if a.id == offer.accommodation_option_id), None)
    hotel_by_id = {h.id:h for h in bundle.hotels}
    stays = [s for s in accommodation.stay_items if s.hotel_id in hotel_by_id] if accommodation else []
    hotel = None
    if stays:
        h = hotel_by_id[stays[0].hotel_id]
        hotel = {'name':h.name,'city':h.location.city if h.location else None,'stars':h.star_rating}
    meal = stays[0].meal_plan if stays else None
    duration = duration_data(p.duration)
    reviewed = p.extra_attributes.get('normalization_status') == 'reviewed'
    guide = p.guided is True or any('راهنما' in s.description for s in p.services) or any('راهنما' in str(s.get('text','')) for s in p.extra_attributes.get('source_sections',[]))
    kind = 'day_trip' if duration['bucket']=='day_trip' else 'package' if accommodation and 'flight' in modes and bundle.agency.id=='tahagasht' else 'group_tour' if reviewed and guide and p.duration.days and p.duration.days>1 and fixed else 'other'
    return {'result_id':p.id+':'+offer.id,'tour_id':p.id,'offer_id':offer.id,
            'agency':{'id':bundle.agency.id,'name_fa':'طاهاگشت' if bundle.agency.id=='tahagasht' else 'دالاهو'},
            'title':p.title,'image':None,'trip_kind':kind,
            'route':{'origin':{'city':city,'meeting_point':meeting},'stops':stops,'return_to_origin':bool(p.return_destination)},
            'date':date,'duration':duration,'transport_modes':modes,'hotel':hotel,'meal_plan':meal,
            'price':offer_price(offer),'availability':{'status':offer.availability_status,'checked_at':offer.availability_checked_at},
            'match':{'score':1,'matched':[],'unknown':[],'relaxed':False},
            'freshness':{'listing_checked_at':p.listing_checked_at},
            'capabilities':{'live_quote':bool(bundle.agency.id=='tahagasht' and accommodation and 'flight' in modes and date['kind']=='on_request')},'source_url':public_url(p.canonical_url or offer.booking_url)}


def build(catalog_path, gazetteer_path):
    places = json.loads(Path(gazetteer_path).read_text())
    by_name = place_lookup(places)
    places_by_id = {p['id']:p for p in places}
    pool = {'tahagasht':[], 'dalahoo':[]}
    details = {}
    with TourCatalog(catalog_path,readonly=True) as catalog:
        for row in catalog.db.execute("SELECT agency_id,bundle_json FROM products WHERE agency_id IN ('tahagasht','dalahoo') ORDER BY id"):
            bundle = NormalizedTourBundle.model_validate_json(row['bundle_json'])
            if not current_bundle(bundle):
                continue
            for offer in bundle.offers:
                if offer.availability_status in ('sold_out','expired') or offer_expired(offer,bundle) or 'excluded_by_source_page' in offer.quality_flags:
                    continue
                result = make_result(bundle,offer,by_name,places_by_id)
                pool[row['agency_id']].append(result)
                if bundle.product.id not in details:
                    details[bundle.product.id] = {'tour_id':bundle.product.id,'title':bundle.product.title,
                      'agency':result['agency'],'source_url':result['source_url'],
                      'itinerary':[{'day_number':x.day_number,'title':x.title,'description':x.description} for x in bundle.product.itinerary[:18]],
                      'hotels':[{'name':h.name,'city':h.location.city if h.location else None,'stars':h.star_rating} for h in bundle.hotels[:12]],
                      'services':[{'description':s.description,'inclusion_status':s.inclusion_status} for s in bundle.product.services[:16]],
                      'offers':[]}
                details[bundle.product.id]['offers'].append(result)
    # Fixed selection intentionally spans price/date/meeting-point variants and multiple offers on a product.
    selected=[]
    for agency in ('dalahoo','tahagasht'):
        rows=pool[agency]
        by_tour={}
        for x in rows:
            by_tour.setdefault(x['tour_id'],[]).append(x)
        first=[]
        for variants in by_tour.values():
            variants.sort(key=lambda x:(x['trip_kind']!='package',x['hotel'] is None,x['price']['kind']=='quote_required',x['title']))
            first.append(variants[0])
        if agency=='dalahoo':
            day=sorted((x for x in first if x['trip_kind']=='day_trip'),key=lambda x:(x['availability']['status']!='limited',x['title']))
            longer=[x for x in first if x['trip_kind']!='day_trip']
            chosen=day[:16]+longer[:14]
        else:
            package=[x for x in first if x['trip_kind']=='package']
            other=[x for x in first if x['trip_kind']!='package']
            chosen=package[:23]+other[:4]
            if package:
                chosen += [x for x in by_tour[package[0]['tour_id']] if x['offer_id']!=package[0]['offer_id']][:3]
        selected += list({x['result_id']:x for x in chosen}.values())[:30]
    selected=selected[:60]
    ids={x['tour_id'] for x in selected}
    details={k:v for k,v in details.items() if k in ids}
    # Keep one agency's real offer choices bounded for detail-preview rendering.
    for detail in details.values():
        detail['offers']=detail['offers'][:12]
    counts=Counter(x['agency']['id'] for x in selected)
    agency_meta=[{'id':k,'name_fa':'طاهاگشت' if k=='tahagasht' else 'دالاهو',
                  'trip_kinds':sorted({x['trip_kind'] for x in selected if x['agency']['id']==k}),
                  'capabilities':{'live_quote':k=='tahagasht'},'current_count':counts[k],
                  'last_refreshed_at':max((x['freshness']['listing_checked_at'] or '' for x in selected if x['agency']['id']==k),default=None),
                  'stale':False} for k in ('tahagasht','dalahoo')]
    cities={x['route']['origin']['city']['id']:x['route']['origin']['city'] for x in selected if x['route']['origin']['city']}
    destinations={s['id']:s for x in selected for s in x['route']['stops'] if s['id']}
    place_rows=[]
    for p in places:
        if p['id'] not in cities and p['id'] not in destinations:
            continue
        count=sum(p['id'] == (x['route']['origin']['city'] or {}).get('id') or any(s['id']==p['id'] for s in x['route']['stops']) for x in selected)
        place_rows.append({'id':p['id'],'kind':p['kind'],'name_fa':p['name_fa'],'parent_name_fa':p.get('region') or p.get('country_code'),'count':count})
    facets={'origin_cities':[{'id':v['id'],'name_fa':v['name_fa'],'count':sum((x['route']['origin']['city'] or {}).get('id')==v['id'] for x in selected)} for v in cities.values()],
            'destinations':[{'id':v['id'],'name_fa':v['name_fa'],'count':sum(any(s['id']==v['id'] for s in x['route']['stops']) for x in selected)} for v in destinations.values()],
            'trip_kinds':[{'id':k,'count':sum(x['trip_kind']==k for x in selected)} for k in ('package','group_tour','day_trip','other')],
            'duration_buckets':[{'id':k,'count':sum(x['duration']['bucket']==k for x in selected)} for k in ('day_trip','1_3_nights','4_7_nights','8_plus_nights','flexible')],
            'transport_modes':[{'id':k,'count':sum(k in x['transport_modes'] for x in selected)} for k in ('flight','train','bus','car','walking')],
            'meal_plans':[{'id':k,'count':sum(x['meal_plan']==k for x in selected)} for k in ('BB','HB','FB','AI','RO')],
            'stars':[{'id':k,'count':sum(bool(x['hotel'] and x['hotel']['stars'] is not None and x['hotel']['stars']>=k) for x in selected)} for k in (3,4,5)],
            'price_range_irr':{'min':str(min((Decimal(x['price']['per_person_irr']) for x in selected if x['price']['per_person_irr']),default=Decimal(0))),
                               'max':str(max((Decimal(x['price']['per_person_irr']) for x in selected if x['price']['per_person_irr']),default=Decimal(0)))},
            'date_range':{'from':min((x['date']['start'] for x in selected if x['date']['start']),default=None),
                          'to':max((x['date']['start'] for x in selected if x['date']['start']),default=None)}}
    unknown_origin = next(x for x in selected if x['route']['origin']['city'] is None)
    known_origin = next(x for x in selected if x['route']['origin']['city'] is not None)
    relaxed_example = copy.deepcopy(unknown_origin)
    relaxed_example['match'] = {'score':0.5,'matched':[],'unknown':['origin_city'],'relaxed':True}
    strict_example = copy.deepcopy(known_origin)
    strict_example['match'] = {'score':1,'matched':['origin_city'],'unknown':[],'relaxed':False}
    def response(rows, applied, cursor=None, total=None, agency_counts=None):
        return {'results':rows,'total':len(rows) if total is None else total,'next_cursor':cursor,
                'agency_counts':dict(Counter(x['agency']['id'] for x in rows)) if agency_counts is None else agency_counts,
                'facets':facets,'applied':applied,'warnings':[],'catalog_version':'preview-'+str(len(selected))}
    return {'generated_at':datetime.now(timezone.utc).isoformat(),
            'meta':{'agencies':agency_meta,'facets':facets},'places':place_rows,
            'search':{'results':selected,'total':len(selected),'next_cursor':None,'agency_counts':dict(counts),
                      'facets':facets,'applied':{},'warnings':[],'catalog_version':'preview-'+str(len(selected))},
            'details':details,
            'states':{'empty':{'results':[],'total':0,'next_cursor':None,'agency_counts':{},'facets':facets,'applied':{},'warnings':[],'catalog_version':'preview-empty'},
                      'partial_failure':{'agency_id':'dalahoo','message':'داده‌های دالاهو موقتاً در دسترس نیست.'},
                      'stale_agency':{'id':'dalahoo','stale':True},
                      'relaxed_unknown':response([relaxed_example],{'origin_city_id':known_origin['route']['origin']['city']['id'],'match_mode':'relaxed'}),
                      'strict':response([strict_example],{'origin_city_id':known_origin['route']['origin']['city']['id'],'match_mode':'strict'}),
                      'pagination':response(selected[:20],{'limit':20},'20',len(selected),dict(counts)),
                      'catalog_changed':{'status':409,'message':'نتایج به‌روز شد'},
                      'network_error':{'message':'ارتباط برقرار نشد. دوباره تلاش کنید.'}}}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--catalog',required=True)
    parser.add_argument('--places',required=True)
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    fixture=build(args.catalog,args.places)
    Path(args.output).write_text(json.dumps(fixture,ensure_ascii=False,separators=(',',':'))+'\n')
    print('offers',fixture['search']['total'],'agencies',fixture['search']['agency_counts'],'bytes',Path(args.output).stat().st_size)

"""Source-owned v2 interpretation of reviewed Dalahoo bundles."""
from travel_crawlers.core.places import resolve
from travel_crawlers.normalization import text_key
import json
import re
from pathlib import Path

GEOGRAPHY=json.loads(Path(__file__).with_name('geography.json').read_text())

FILTERS = dict(origin_city='partial', destination='partial', dates='exact', duration='partial',
               price='partial', stars='partial', meal_plan='unsupported', transport='partial',
               availability='partial', live_quote=False)
# Same source address explicitly labelled Tehran on trip 33426, operator CDP
# 2026-10-12T12:42:20Z. Exact full-address equality only, never all Argentine text.
BOARDING_CITIES = {text_key('میدان آرژانتین، بالاتر از فروشگاه شهروند'): 'تهران'}
BOARDING_CITIES.update({text_key(row['address']):row['city'] for row in GEOGRAPHY['boarding']})


def origin_city(location):
    if location and not location.city:
        name = BOARDING_CITIES.get(text_key(location.address or location.name or ''))
        return resolve([name]) if name else None
    return None


def visited_regions(bundle):
    """Explicit target areas, separate from individual (possibly transit) stops."""
    rows={}
    for source in bundle.sources:
        for field in source.raw_payload.get('glance',[]):
            label=text_key(field.get('label',''))
            if label not in {'استان مورد بازدید','استان های مورد بازدید','کشور مورد بازدید','کشورهای مورد بازدید'}:
                continue
            whole=resolve([field.get('value')],kind='country' if 'کشور' in label else 'province')
            names=([field.get('value')] if whole else
                   GEOGRAPHY.get('region_groups',{}).get(text_key(field.get('value',''))) or
                   re.split(r'[,،؛/]|\s+و\s+',field.get('value','')))
            for name in names:
                p=resolve([name.strip()],kind='country' if 'کشور' in label else 'province')
                if p:
                    rows[p['id']]=dict(id=p['id'],kind=p['kind'],name_fa=p['name_fa'],country_code=p.get('country_code'),
                        evidence=dict(source_url=source.source_url,observed_at=source.observed_at,content_hash=source.content_hash,
                                      selector=field.get('selector'),label=field.get('label'),value=field.get('value')))
    return list(rows.values())


def origin_evidence(location):
    if not location:return None
    value=text_key(location.address or location.name or '')
    return next((row['evidence'] for row in GEOGRAPHY['boarding'] if text_key(row['address'])==value),None)


def unresolved_reason(location):
    value=text_key(location.name or location.city or '')
    return 'ambiguous' if value in {text_key(v['name']) for v in GEOGRAPHY['ambiguous']} else 'unresolved'


def trip_kind(bundle, duration, departures, modes, stays):
    if duration['nights'] == 0 and duration['days'] == 1:
        return 'day_trip'
    # Agency parser's reviewed daily program establishes a fixed group execution;
    # guide evidence is required separately rather than assumed from the brand.
    guided = bundle.product.guided is True or any('راهنما' in s.description for s in bundle.product.services)
    sections = bundle.product.extra_attributes.get('source_sections', [])
    guided = guided or any(any(term in s.get('text', '') for term in ('راهنما', 'تیم سرپرستی', 'تورلیدر')) for s in sections)
    reviewed = bundle.product.extra_attributes.get('normalization_status') == 'reviewed'
    multiple = (duration['days'] or 0) > 1 or (duration['nights'] or 0) > 0
    return 'group_tour' if reviewed and guided and multiple and any(d.schedule_type=='fixed' for d in departures) else 'other'


def base_line(line):
    # Domestic p_select default registration is the unqualified per-person base;
    # explicitly child/companion/extra-bed rates never become the adult base.
    return line.traveler_category == 'unspecified' and line.charge_basis == 'per_person'

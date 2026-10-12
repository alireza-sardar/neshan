"""Developer-interpreted public programs, compiled into bounded offline rules.

Program fingerprints detect semantic drift, not source unavailability. Execution
IDs, dates, origins, money and status are never copied from review representatives.
"""
import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

DIGITS=str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','01234567890123456789')

def canonical(value):
    return re.sub(r'\s+',' ',value.translate(DIGITS).replace('\u200c',' ')).strip()

def fingerprint(data):
    text=' '.join(canonical(p['text']) for p in data['program'])
    if not data['program']:
        # Films/events have no day table. Their synopsis is not a travel route:
        # bind the complete event prose and explicit venue/mode labels instead.
        text=json.dumps({'sections':[{**s,'text':canonical(s['text'])} for s in data['sections']
                                    if s['selector'].startswith(('.attraction','.some'))],
                         'venue_modes':[{**g,'value':canonical(g['value'])} for g in data['glance']
                                        if canonical(g['label']) in {'محل حرکت','محل برگزاری','وسیله نقلیه اصلی','وسیله نقلیه محلی'}]},
                        ensure_ascii=False,sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()

@lru_cache(maxsize=1)
def reviews():
    # Fixed maintained rule file, not dynamically retained crawl responses.
    path=Path(__file__).with_name('program_reviews.json')
    if path.stat().st_size>128*1024:raise ValueError('narrative_rule_size_limit')
    rows=json.loads(path.read_text())
    if len(rows)>100:raise ValueError('narrative_rule_count_limit')
    return {r['program_sha256']:r for r in rows}

def review_for(data):
    result=reviews().get(fingerprint(data))
    if result and len(result['days'])==len(data['program']):return result
    return None

def ordered_stops(review):
    result=list(review.get('onsite_stops',[]))
    for day in review['days']:
        for name in day['stops']:
            # Continuing the same visit over midnight is not another movement;
            # later returns to the same location remain in their original order.
            if not result or result[-1]!=name:result.append(name)
    return result

CATEGORY={'hotel':'هتل','eco_lodge':'اقامت گاه بوم گردی',
          'rural_cottage':'کلبه روستایی','camp':'کمپ (چادر)','local_house':'خانه محلی'}

def reviewed_stays(data,review,glance):
    if not review:return []
    table=canonical(' '.join(s['text'] for s in data['sections'] if s['selector'].startswith('.tableres2')))
    declared=canonical(glance.get('اقامت',''))
    # Compare the entire owned membership, not just presence of a surviving
    # label. Exact responsive copies collapse; a different cell must be reviewed.
    cell_pattern=r'(?:هتل(?:\s*[0-5]\*)?|اقامت گاه بوم گردی|کلبه روستایی|کمپ\s*\(چادر\)|خانه محلی)\s*\([^()]*\)'
    actual={canonical(m) for m in re.findall(cell_pattern,table)}
    expected={s['cell'] for s in review['stays']}
    if actual!=expected:return []
    result=[];seen=set()
    for stay in review['stays']:
        category=CATEGORY[stay['property_type']]
        counts=re.findall(r'(\d+)\s*شب\s*'+re.escape(category),declared)
        if stay['cell'] not in table or len(counts)!=1 or category in seen:return []
        seen.add(category)
        stars=re.search(r'هتل\s*([0-5])\*',stay['cell'])
        name=stay['cell']
        if stay['named']:name=re.search(r'\(([^()]+)\)\s*$',name)[1]
        result.append({**stay,'name':name,'nights':int(counts[0]),'stars':int(stars[1]) if stars else None})
    # Do not silently omit an additional declared lodging category.
    applicable=sum(int(n) for n in re.findall(r'(\d+)\s*شب',declared))-sum(int(n) for n in re.findall(r'(\d+)\s*شب\s*وسیل[ۀه]',declared))
    if sum(s['nights'] for s in result)!=applicable:return []
    return result

def vehicle_only_nights(glance):
    text=canonical(glance.get('اقامت',''))
    all_counts=re.findall(r'(\d+)\s*شب',text)
    vehicle=re.findall(r'(\d+)\s*شب\s*وسیل[ۀه]',text)
    return bool(all_counts and len(all_counts)==len(vehicle))

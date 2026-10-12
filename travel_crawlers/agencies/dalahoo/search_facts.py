"""Source-owned v2 interpretation of reviewed Dalahoo bundles."""
from travel_crawlers.core.places import resolve
from travel_crawlers.normalization import text_key

FILTERS = dict(origin_city='partial', destination='partial', dates='exact', duration='partial',
               price='partial', stars='partial', meal_plan='unsupported', transport='partial',
               availability='partial', live_quote=False)
# Same source address explicitly labelled Tehran on trip 33426, operator CDP
# 2026-10-12T12:42:20Z. Exact full-address equality only, never all Argentine text.
BOARDING_CITIES = {text_key('میدان آرژانتین، بالاتر از فروشگاه شهروند'): 'تهران'}


def origin_city(location):
    if location and not location.city:
        name = BOARDING_CITIES.get(text_key(location.address or location.name or ''))
        return resolve([name]) if name else None
    return None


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

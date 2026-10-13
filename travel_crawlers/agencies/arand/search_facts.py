"""Source-owned Arand interpretation for the common offer search projection."""
from travel_crawlers.core.places import resolve
from travel_crawlers.normalization import text_key

FILTERS = dict(
    origin_city='partial', destination='partial', dates='exact', duration='partial',
    price='partial', stars='partial', meal_plan='unsupported', transport='partial',
    availability='partial', live_quote=False,
)

# The source prints two province names without a separator in this exact value.
# This is a reviewed source phrase, not a generic whitespace splitter.
REGION_GROUPS = {text_key('اردبیل گیلان'): ('اردبیل', 'گیلان')}


def visited_regions(bundle):
    """Published destination countries/provinces, separate from ordered stops."""
    regions = {}
    for source in bundle.sources:
        if source.source_type != 'detail_page':
            continue
        for field in source.raw_payload.get('glance', []):
            label = text_key(field.get('label') or '')
            if label not in {'استان مورد بازدید', 'استان های مورد بازدید', 'کشور مورد بازدید'}:
                continue
            value = field.get('value') or ''
            kind = 'country' if 'کشور' in label else 'province'
            names = REGION_GROUPS.get(text_key(value), (value,))
            for name in names:
                place = resolve([name], kind=kind)
                if place:
                    regions[place['id']] = dict(
                        id=place['id'], kind=place['kind'], name_fa=place['name_fa'],
                        country_code=place.get('country_code'),
                        evidence=dict(source_url=source.source_url, observed_at=source.observed_at,
                                      content_hash=source.content_hash, selector='#glance_tour',
                                      label=field['label'], value=value),
                    )
    return list(regions.values())


def origin_city(location):
    # The crawler already copies an explicit source city to Location.city.
    # Address wording on its own is not a reviewed city gazetteer match.
    return None


def trip_kind(bundle, duration, departures, modes, stays):
    if duration['days'] == 1 and duration['nights'] == 0:
        return 'day_trip'
    sections = bundle.product.extra_attributes.get('source_sections') or []
    supervised = bundle.product.guided is True or any(
        any(word in (section.get('text') or '') for word in ('تیم سرپرستی', 'راهنما', 'تورلیدر'))
        for section in sections if isinstance(section, dict)
    )
    reviewed = bundle.product.extra_attributes.get('normalization_status') == 'reviewed'
    multiple = (duration['days'] or 0) > 1 or (duration['nights'] or 0) > 0
    if reviewed and supervised and multiple and any(d.schedule_type == 'fixed' for d in departures):
        return 'group_tour'
    return 'other'


def base_line(line):
    # Arand's source form labels the adult per-person amount without a traveler
    # category. Child or other category lines never become the adult base.
    return line.traveler_category == 'unspecified' and line.charge_basis == 'per_person'

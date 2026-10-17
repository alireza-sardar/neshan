"""Reviewed Narvan facts for unified search; no collection or inferred inventory."""
import re

from travel_crawlers.core.places import resolve
from travel_crawlers.normalization import text_key

FILTERS = dict(
    origin_city='partial', destination='partial', dates='exact', duration='partial',
    price='partial', stars='partial', meal_plan='unsupported', transport='partial',
    availability='partial', live_quote=False,
)

# Same agency, exact departure address: the cart and Khalkhal pages publish this
# top fact and explicitly depart Tehran in day one (operator CDP 2026-10-17).
# This does not resolve another agency's/address's Argentine-square substring.
BOARDING = {
    text_key('میدان آرژانتین'): dict(
        city='تهران', source_url='https://narvanecotour.com/kalardasht-to-motel-ghoo/',
        observed_at='2026-10-17', selector='.jet-listing-grid__item',
        claim='صبح زود از تهران به سمت کلاردشت حرکت می‌کنیم.',
        boarding_claim='از میدان آرژانتین',
    ),
}

# Geographic icon is destination context, never origin. Ambiguous city/province
# names (Tehran, Isfahan, Hamedan) are deliberately absent from this review.
REGION_PHRASES = {
    text_key('اردبیل - گیلان'): ('اردبیل', 'گیلان'),
    text_key('فارس'): ('فارس',),
    text_key('گیلان'): ('گیلان',),
    text_key('مازندران'): ('مازندران',),
    text_key('کردستان'): ('کردستان',),
}
# These words explicitly name destination countries in authored tour headings.
# They are not an itinerary vocabulary: airport connections cannot add countries.
COUNTRIES = ('ژاپن', 'برزیل', 'اتیوپی', 'کنیا', 'قرقیزستان', 'قزاقستان',
             'روسیه', 'پرو', 'ویتنام', 'نروژ', 'ایسلند', 'هند')


def origin_city(location):
    if not location or location.city or location.country_code not in (None, 'IR'):
        return None
    row = BOARDING.get(text_key(location.address or location.name or ''))
    return resolve([row['city']], country='IR') if row else None


def origin_evidence(location):
    # A source-owned city needs no fallback citation from another tour.
    if not location or location.city:
        return None
    return BOARDING.get(text_key(location.address or location.name or ''))


def visited_regions(bundle):
    regions = {}
    for source in bundle.sources:
        if source.source_type != 'detail_page':
            continue
        data = source.raw_payload
        claims = []
        if data.get('family') == 'domestic':
            for value in data.get('map_places', []):
                for name in REGION_PHRASES.get(text_key(value), ()):
                    claims.append((name, 'province', value, 'svg.e-fas-map-marked-alt'))
        elif data.get('family') == 'international':
            title = data.get('title') or ''
            for name in COUNTRIES:
                if re.search(r'(?<!\w)' + re.escape(text_key(name)) + r'(?!\w)', text_key(title)):
                    claims.append((name, 'country', title, 'h1'))
        for name, kind, claim, selector in claims:
            place = resolve([name], kind=kind)
            if place:
                regions[place['id']] = dict(
                    id=place['id'], kind=place['kind'], name_fa=place['name_fa'],
                    country_code=place.get('country_code'),
                    evidence=dict(source_url=source.source_url, observed_at=source.observed_at,
                                  content_hash=source.content_hash, selector=selector, value=claim),
                )
    return list(regions.values())


def trip_kind(bundle, duration, departures, modes, stays):
    if duration['days'] == 1 and duration['nights'] == 0:
        return 'day_trip'
    product = bundle.product
    guided = product.guided is True or any(
        any(term in text_key(value) for term in ('راهنما', 'سرپرست', 'لیدر'))
        for group in product.extra_attributes.get('source_services', [])
        for value in group.get('values', [])
    )
    multiple = (duration['days'] or 0) > 1 or (duration['nights'] or 0) > 0
    reviewed = product.extra_attributes.get('route_review_status') in ('reviewed', 'derived')
    if guided and multiple and reviewed and any(d.schedule_type == 'fixed' for d in departures):
        return 'group_tour'
    return 'other'


def base_line(line):
    # The normalizer owns cart/person-capacity evidence. Unknown, single-room and
    # child rates cannot be reinterpreted as the default adult base here.
    return line.traveler_category == 'unspecified' and line.charge_basis == 'per_person'

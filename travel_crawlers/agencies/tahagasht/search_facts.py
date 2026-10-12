"""Source-owned v2 interpretation of Tahagasht package fields."""
import re
FILTERS = dict(origin_city='partial', destination='partial', dates='partial', duration='partial',
               price='partial', stars='partial', meal_plan='partial', transport='partial',
               availability='unsupported', live_quote=True)


def included_text(bundle):
    return ' '.join(s.description for s in bundle.product.services if s.inclusion_status == 'included')


def origin_city(location):
    return None


def trip_kind(bundle, duration, departures, modes, stays):
    configs = bundle.product.extra_attributes.get('search_configurations', [])
    online = any(c.get('tour-package-search') == '1' and c.get('origin-code') and c.get('dest-code') for c in configs)
    # Trip kind belongs to the published product; an unbound advertisement does
    # not lose package kind, and this does not assign its rate to any hotel.
    source_flight = 'flight' in modes or any(s.mode == 'flight' for t in bundle.transport_options for s in t.segments)
    text = included_text(bundle)
    source_hotel = bool(stays or bundle.hotels) or ('هتل' in text and ('اقامت' in text or 'شب' in text))
    return 'package' if online or (source_flight and source_hotel) else 'other'


def transport_modes(bundle, offer, modes):
    configs = bundle.product.extra_attributes.get('search_configurations', [])
    if not modes and any(c.get('tour-package-search') == '1' and c.get('origin-code') and c.get('dest-code') for c in configs):
        modes = ['flight']  # observed flight+hotel booking flow, not an inferred flight segment
    # Product inclusion claims apply to the package, never to alternative
    # transport choices. Explicitly optional/alternative wording is not used.
    for mode, word in [('flight', 'پرواز'), ('bus', 'اتوبوس')]:
        claims = [s.description for s in bundle.product.services if s.inclusion_status == 'included' and word in s.description]
        if any(not any(w in re.sub(r'\([^()]*\)', '', claim) for w in ('اختیاری', ' یا ', 'به انتخاب', 'در صورت')) for claim in claims):
            modes = [*modes, mode]
    return sorted(set(modes))


def base_line(line):
    return False

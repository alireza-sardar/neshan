"""Reviewed exact place aliases; no fuzzy geocoding or private Maps records."""
import json
from pathlib import Path
from travel_crawlers.normalization import text_key

PLACES = json.loads(Path(__file__).with_name('search_places.json').read_text())
BY_ID = {p['id']: p for p in PLACES}
ALIASES = {}
for place in PLACES:
    for alias in [place['name_fa'], place.get('name_en'), *place.get('aliases', [])]:
        if alias:
            ALIASES.setdefault(text_key(alias), set()).add(place['id'])


def candidates(values, *, country=None, kind='city', agency=None, source_tour_id=None, context_regions=()):
    matches = set()
    for value in values:
        if value:
            matches.update(ALIASES.get(text_key(value), ()))
    kinds = (kind,) if isinstance(kind,str) else kind
    matches = {id for id in matches if BY_ID[id]['kind'] in kinds and
               (not country or BY_ID[id].get('country_code') in (None,country)) and
               (not BY_ID[id].get('source_tour_ids') or source_tour_id in BY_ID[id]['source_tour_ids'].get(agency,())) and
               (not BY_ID[id].get('source_regions') or set(context_regions).intersection(BY_ID[id]['source_regions'].get(agency,())))}
    return [BY_ID[id] for id in sorted(matches)]


def resolve(values, **context):
    matches=candidates(values,**context)
    return matches[0] if len(matches)==1 else None


def city(location):
    if not location:
        return None
    return resolve([location.city, location.code, location.name, *location.aliases,
                    *location.names_by_language.values()], country=location.country_code)


def public(place):
    return {k: place.get(k) for k in ('id', 'kind', 'name_fa', 'name_en', 'aliases', 'country_code', 'region')}


def stop_candidates(location,agency=None,source_tour_id=None,context_regions=()):
    return candidates([location.name,location.city,location.code,*location.aliases,*location.names_by_language.values()],
                   country=location.country_code,kind=('city','attraction'),agency=agency,source_tour_id=source_tour_id,context_regions=context_regions)


def stop(location,agency=None,source_tour_id=None,context_regions=()):
    matches=stop_candidates(location,agency,source_tour_id,context_regions)
    return matches[0] if len(matches)==1 else None


def ancestors(place):
    ids = [place['id']]
    if place.get('country_code'):
        country = 'place:' + place['country_code'].lower()
        if country in BY_ID:
            ids.append(country)
    if place.get('region_id'):
        ids.append(place['region_id'])
    return ids

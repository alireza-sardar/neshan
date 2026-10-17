"""Alibaba-owned unified search interpretation."""
from travel_crawlers.core.places import resolve

FILTERS=dict(origin_city='partial',destination='partial',dates='exact',duration='exact',
    price='partial',stars='partial',meal_plan='partial',transport='partial',
    availability='partial',live_quote=False)


def origin_city(location):
    if location and location.city:
        return resolve([location.city],kind='city')
    return None


def visited_regions(bundle):
    rows={}
    for source in bundle.sources:
        record=source.raw_payload
        if record.get('family')!='group':continue
        for item in record.get('destinations',[]):
            name=item.get('name') or ''
            country=name.split('(')[-1].rstrip(')') if '(' in name else name
            place=resolve([country],kind='country')
            if place:
                rows[place['id']]=dict(id=place['id'],kind=place['kind'],name_fa=place['name_fa'],
                    country_code=place.get('country_code'),evidence=dict(source_url=source.source_url,
                    observed_at=source.observed_at,content_hash=source.content_hash,
                    json_path='group_tour_destinations',value=name))
    return list(rows.values())


def trip_kind(bundle,duration,departures,modes,stays):
    if bundle.product.tour_type=='package':return 'package'
    if duration['days']==1 and duration['nights']==0:return 'day_trip'
    return 'group_tour'


def base_line(line):
    return line.traveler_category=='adult' and line.charge_basis=='per_person' and line.room_occupancy in (None,2)

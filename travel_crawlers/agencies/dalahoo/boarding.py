"""Split expressly labelled boarding alternatives; never infer a trip leg."""
import re
from datetime import datetime
from travel_crawlers.domain import Location


def owned_boardings(text, movement, bundle_parts, evidence):
    product, offers, departures, transport = bundle_parts
    labels = re.fullmatch(r'\s*(تهران):\s*(.+?)\s*؛\s*(کرج):\s*(.+)\s*', text)
    if not labels:
        return offers, departures, transport
    template, departure = offers[0], departures[0]
    owned_offers, owned_departures, owned_transport = [], [], []
    for i, (city, address) in enumerate(((labels[1],labels[2]),(labels[3],labels[4]))):
        origin = Location(name=city+': '+address,city=city,address=address,aliases=[city])
        offer = template.model_copy(deep=True)
        dep = departure.model_copy(deep=True)
        suffix = '' if i == 0 else ':boarding:'+str(i)
        offer.id += suffix; offer.origin = origin
        offer.extra_attributes['boarding_ownership'] = {'selector':'.inaglance .right .row',
                                                       'original_origin':text,'city':city}
        dep.id += suffix
        # The leading time owns Tehran; only an explicitly labelled Karaj time
        # authorizes a timestamp for the second boarding choice.
        clock = re.search(r'کرج:\s*(\d{1,2}:\d{2})',movement) if i else None
        if i:
            dep.start_datetime = None
            if clock and departure.start_datetime:
                hour,minute = map(int,clock[1].split(':'))
                try: dep.start_datetime = datetime.fromisoformat(departure.start_datetime).replace(hour=hour,minute=minute).isoformat()
                except ValueError: pass
        dep.extra_attributes['boarding_origin'] = origin.model_dump(mode='json')
        offer.departure_ids = [dep.id]
        for line in offer.price_lines:
            line.id += suffix;line.offer_id = offer.id
            for component in line.components: component.id += suffix
        for component in offer.price_components: component.id += suffix
        if transport:
            option = transport[0].model_copy(deep=True); option.id += suffix
            for segment in option.segments:segment.id += suffix
            option.segments[0].origin = origin
            option.segments[0].departure_datetime = dep.start_datetime
            offer.transport_option_id = option.id;owned_transport.append(option)
        owned_offers.append(offer);owned_departures.append(dep)
        evidence(offer.id,'origin',text,'.inaglance .right .row',status='derived',
                 derivation='Explicit labelled '+city+' boarding option; common execution fare preserved')
        evidence(dep.id,'start_datetime',movement,'.inaglance .right .row',status='derived' if dep.start_datetime else 'unavailable',
                 derivation='Leading Tehran time' if not i else 'Explicit labelled Karaj time only')
    product.origin_options = [o.origin for o in owned_offers]
    return owned_offers, owned_departures, owned_transport

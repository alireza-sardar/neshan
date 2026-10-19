from datetime import datetime
import re

from travel_crawlers.catalog import content_hash
from travel_crawlers.domain import (
    AccommodationOption, AgencyIdentity, DateSpec, DepartureOption, Duration,
    Evidence, Hotel, Location, MoneyComponent, NormalizedTourBundle, Offer,
    PriceLine, RoomOption, SourceObservation, StayItem, TourProduct,
    TransportOption, TransportSegment,
)

from .adapter import AGENCY as SPEC

AGENCY = AgencyIdentity(
    id='eligasht', slug='eligasht', name='Eligasht / الی گشت',
    website_url=SPEC.origin, names_by_language={'fa': 'الی گشت'},
)
VERSION = 'eligasht-normalizer-6'
AIRPORTS = {
    'THR': ('تهران', 'IR'), 'IKA': ('تهران', 'IR'),
    'IST': ('استانبول', 'TR'), 'AYT': ('آنتالیا', 'TR'),
    'ANK': ('آنکارا', 'TR'), 'DXB': ('دبی', 'AE'),
    'KIH': ('کیش', 'IR'), 'MHD': ('مشهد', 'IR'),
}


def clean(value):
    return re.sub(r'\s+', ' ', str(value or '')).strip()


def loc(code):
    name, country = AIRPORTS.get(code, (code, None))
    return Location(name=name, city=name, country_code=country, code=code, code_system='IATA')


def iso(value):
    return DateSpec(
        original_text=value, original_calendar='gregorian',
        original_year=int(value[:4]), original_month=int(value[5:7]),
        original_day=int(value[8:10]), iso_date=value, precision='day', year_known=True,
    )


def dt(day, value):
    value = clean(value)
    return f'{day}T{value}:00' if re.fullmatch(r'\d\d:\d\d', value) else None


def rooms_from(page):
    root = (page or {}).get('result') or page or {}
    return ((root.get('rooms') or {}).get('items') or root.get('items') or [])


def _source_segment(flight, direction, day, fallback_origin, fallback_destination, identifier):
    segment = flight.get('segment') or {}
    origin = loc(segment.get('departureAirportCode') or flight.get('departureAirportCode') or fallback_origin)
    destination = loc(segment.get('arrivalAirportCode') or flight.get('arrivalAirportCode') or fallback_destination)
    baggage = {
        key: segment.get(key, flight.get(key))
        for key in ('allowedBaggageWeight', 'allowedExtraBaggageWeight', 'allowedBaggageCount', 'allowedBaggageTitle')
        if segment.get(key, flight.get(key)) is not None
    }
    departure = segment.get('departureTime') or flight.get('departureTime')
    arrival = segment.get('arrivalTime') or flight.get('arrivalTime')
    return TransportSegment(
        id=identifier, sequence=0 if direction == 'outbound' else 1,
        direction=direction, mode='flight', origin=origin, destination=destination,
        departure_datetime=flight.get('departureDate') or dt(day, departure),
        arrival_datetime=flight.get('arrivalDate') or dt(day, arrival),
        operator=clean(segment.get('airlineName') or flight.get('airlineName')) or None,
        marketing_carrier=clean(segment.get('airlineCode') or flight.get('airlineCode')) or None,
        operating_carrier=clean(segment.get('departureOperatingAirlineCode') or flight.get('departureOperatingAirlineCode')) or None,
        service_number=clean(segment.get('flightNumber') or flight.get('flightNumber')) or None,
        vehicle_type=clean(segment.get('airplaneName') or flight.get('airplaneName')) or None,
        baggage_allowance=baggage,
        original_text=clean(segment.get('flightTypeTitle') or flight.get('flightTypeTitle')) or None,
    )


def _transport(base, suffix, outbound, inbound, start, end, query, common, *, default, expansion_count=0):
    out_id = str(outbound.get('id') or '')
    back_id = str(inbound.get('id') or '')
    segments = [
        _source_segment(outbound, 'outbound', start, query['departure'], query['arrival'], f'{base}:flight:{suffix}:0'),
        _source_segment(inbound, 'inbound', end, query['arrival'], query['departure'], f'{base}:flight:{suffix}:1'),
    ]
    seats = {'outbound': outbound.get('remainSeat'), 'inbound': inbound.get('remainSeat')}
    return TransportOption(
        id=f'{base}:transport:{suffix}', tour_id=base, segments=segments,
        included_in_package=True,
        extra_attributes={
            'selected_flight_seats': seats,
            'selected_flight_ids': {'outbound': out_id, 'inbound': back_id},
            'is_default_flight_pair': default,
            'cached_flight_alternative_count': expansion_count,
            'flight_options_status': 'partially_expanded' if expansion_count else 'partial_source_site',
            'source_charter': bool(outbound.get('isCharter')),
        },
        **common,
    )


def _price_lines(offer_id, price, adults, source_id, *, label):
    amount = price.get('amount')
    currency = 'IRR' if price.get('currencyCode') in {'Toman', 'IRR'} else price.get('currencyCode')
    factor = '10' if price.get('currencyCode') == 'Toman' else '1'
    exact = str(int(amount) * (10 if factor == '10' else 1))
    derived = str(int(exact) // adults)
    fixed = MoneyComponent(
        id=offer_id + ':total', component_type='package', amount_decimal=exact,
        currency_code=currency, original_amount_text=f'{amount} {price.get("currencyCode")}',
        original_unit=price.get('currencyCode'), canonical_unit_factor=factor,
        charge_basis='per_booking', mandatory=True, included_in_displayed_total=True,
        amount_status='known', source_ids=[source_id],
    )
    indicative = MoneyComponent(
        id=offer_id + ':derived-component', component_type='package', amount_decimal=derived,
        currency_code=currency, original_amount_text=f'تقسیم مجموع {adults} مسافر',
        charge_basis='per_person', mandatory=True, included_in_displayed_total=True,
        amount_status='known', source_ids=[source_id],
    )
    return [
        PriceLine(id=offer_id + ':party', offer_id=offer_id, charge_basis='per_booking',
                  room_occupancy=adults, components=[fixed], original_label=label, source_ids=[source_id]),
        PriceLine(id=offer_id + ':derived', offer_id=offer_id, traveler_category='adult',
                  charge_basis='per_person', room_occupancy=adults, components=[indicative],
                  original_label=f'سهم تقریبی هر نفر از {label}', source_ids=[source_id],
                  quality_flags=['derived_from_fixed_party_total', 'not_traveler_rate']),
    ]


def _usable_price(price):
    amount = (price or {}).get('amount')
    return isinstance(amount, (int, float)) and 0 < amount < 10**10


def _flight_alternatives(page):
    result = (page or {}).get('result') or {}
    return result.get('flights') or []


def _source_currency(price):
    """Compare source currencies without converting any amount."""
    value = clean((price or {}).get('currencyCode'))
    return 'IRR' if value in {'Toman', 'IRR'} else value


def _signed_delta(price):
    """Return a bounded source delta, including an evidenced zero baseline."""
    amount = (price or {}).get('amount')
    if not isinstance(amount, (int, float)) or abs(amount) >= 10**10:
        return None
    return int(amount)


def _selected_flight_delta_baseline(alternatives, selected_outbound_id, package_price):
    """Find the source-owned zero row for the selected flight in this response.

    `search-flights.totalPrice` is the displayed signed change from that row;
    it is not a package total.  Require the row to be in the same response and
    currency before deriving any alternative package amount.
    """
    for row in alternatives:
        if clean(row.get('id')) != selected_outbound_id:
            continue
        price = row.get('totalPrice') or {}
        amount = _signed_delta(price)
        if amount == 0 and _source_currency(price) == _source_currency(package_price):
            return price
    return None


def normalize(raw):
    query = raw.payload['query']
    data = raw.payload['result']
    result = data.get('result') or {}
    start, end = query['departureDate'], query['arrivalDate']
    base = f'eligasht:{query["departure"]}:{query["arrival"]}:{start}:{end}'
    source_id = base + ':api:' + content_hash(data)[:12]
    common = {'agency_id': 'eligasht', 'source_ids': [source_id], 'observed_at': raw.observed_at, 'extraction_version': VERSION}
    origin, destination = loc(query['departure']), loc(query['arrival'])
    nights = max(0, (datetime.fromisoformat(end) - datetime.fromisoformat(start)).days)
    family = f'eligasht:package-family:{query["departure"]}:{query["arrival"]}:{nights}'
    product = TourProduct(
        id=base, source_tour_id=base, title=f'تور {destination.name} از {origin.name}',
        canonical_url=f'https://www.eligasht.com/tours/{query["arrival"].lower()}',
        source_urls=[raw.reference.source_url], origin_options=[origin], destination_stops=[destination],
        route_order_known=True, duration=Duration(days=nights + 1, nights=nights, original_text=f'{nights} شب'),
        publication_status='listed', listing_visibility='visible', currently_offered=False,
        listing_checked_at=raw.observed_at, current_listing_urls=[raw.reference.source_url], **common,
    )
    departure_id = base + ':departure'
    departure = DepartureOption(
        id=departure_id, tour_id=base, source_departure_id=start, schedule_type='fixed',
        start=iso(start), end=iso(end), duration=product.duration, availability_status='available', **common,
    )
    selected_outbound = result.get('departureFlight') or {}
    selected_inbound = result.get('arrivalFlight') or {}
    selected_ids = (str(selected_outbound.get('id') or ''), str(selected_inbound.get('id') or ''))
    selected_seats = {'outbound': selected_outbound.get('remainSeat'), 'inbound': selected_inbound.get('remainSeat')}
    flight_pages = raw.payload.get('flight_pages') or {}
    selected_transport = _transport(base, 'selected', selected_outbound, selected_inbound, start, end, query, common,
                                    default=True, expansion_count=len(flight_pages))
    transports = [selected_transport]
    sources = [SourceObservation(
        id=source_id, agency_id='eligasht', source_url=raw.reference.source_url,
        observed_at=raw.observed_at, source_type='api', content_hash=content_hash(data),
        raw_payload={'query': {key: value for key, value in query.items() if key != 'searchKey'}, 'result': result},
    )]
    evidence = [Evidence(
        id=base + ':booking-cta', entity_id=base, field_path='booking.cta', source_id=source_id,
        json_path='result.hotels.items[*].room.isOfflineReservation',
        raw_value={'required_api_fields': ['room.price.amount', 'room.isOfflineReservation', 'room.reservationState'],
                   'dom_contract': 'enabled CTA observed for priced non-offline row including remainRoom=0'},
        extraction_method='api_field+observed_dom_contract', confidence=.9, observed_at=raw.observed_at,
    )]
    pages = raw.payload.get('pages')
    page_iter = pages if pages is not None else [data]
    room_pages = raw.payload.get('room_pages') or {}
    hotels, accommodations, offers = [], [], []
    rejected = {'no_positive_flight_seats': 0, 'offline_reservation': 0,
                'sold_out_reservation_state': 0, 'invalid_price': 0,
                'invalid_alternative_flight_delta': 0,
                'alternative_package_total_unverified': 0,
                'no_alternative_flight_seat': 0}
    alternative_counts = {'flight_options': 0, 'package_offers': 0, 'unpriced_options': 0}
    selected_flights_usable = all(isinstance(selected_seats[key], (int, float)) and selected_seats[key] > 0
                                  for key in selected_seats)
    adults = max(1, query.get('passengers', [{'adultCount': 2}])[0].get('adultCount', 2))
    for page in page_iter:
        for index, hotel_row in enumerate(((page.get('result') or {}).get('hotels') or {}).get('items') or []):
            hotel_source_id = str(hotel_row.get('id') or index)
            cached_rooms = room_pages.get(hotel_source_id)
            default_room = hotel_row.get('room') or {}
            room_rows = rooms_from(cached_rooms) or [default_room]
            # `search-flights` is keyed to the default search-row room.  The
            # rooms endpoint may omit that row, so keep its independent source
            # evidence rather than attaching its flight alternatives to a
            # neighboring room.
            default_room_id = clean(default_room.get('roomId'))
            if cached_rooms and default_room_id and not any(clean(item.get('roomId')) == default_room_id for item in room_rows):
                room_rows = [*room_rows, default_room]
            room_status = 'expanded' if cached_rooms else 'partial_source_site'
            rating = hotel_row.get('rating')
            rating = rating if isinstance(rating, (int, float)) and rating >= 0 else None
            hotel_id = f'{base}:hotel:{hotel_source_id}'
            hotel = Hotel(
                id=hotel_id, source_hotel_id=hotel_source_id, name=clean(hotel_row.get('name')) or 'هتل نامشخص',
                location=Location(name=clean(hotel_row.get('city')) or None, city=clean(hotel_row.get('city')) or None,
                                  district=clean(hotel_row.get('location')) or None, address=clean(hotel_row.get('location')) or None),
                star_rating=rating, extra_attributes={'source_hotel_area': hotel_row.get('location')}, **common,
            )
            if not any(item.id == hotel_id for item in hotels):
                hotels.append(hotel)
            for room_index, room in enumerate(room_rows):
                price = room.get('price') or hotel_row.get('price') or {}
                state = clean(room.get('reservationState')).casefold()
                offline = room.get('isOfflineReservation') is True
                if not selected_flights_usable:
                    rejected['no_positive_flight_seats'] += 1
                    continue
                if offline:
                    rejected['offline_reservation'] += 1
                    continue
                if any(value in state for value in ('sold', 'unavailable', 'ناموجود', 'تکمیل')):
                    rejected['sold_out_reservation_state'] += 1
                    continue
                if not _usable_price(price):
                    rejected['invalid_price'] += 1
                    continue
                room_source_id = clean(room.get('roomId') or room_index)
                offer_id = f'{base}:offer:{hotel_source_id}:{room_source_id}'
                accommodation_id = f'{base}:acc:{hotel_source_id}:{room_index}'
                stock = room.get('remainRoom')
                accommodations.append(AccommodationOption(
                    id=accommodation_id, tour_id=base, selection_mode='fixed',
                    stay_items=[StayItem(hotel_id=hotel_id, nights=nights, meal_plan=clean(room.get('boardTitle')) or None,
                                         room_options=[RoomOption(id=f'{accommodation_id}:room:{room_source_id}', name=clean(room.get('title')) or None)])],
                    **common,
                ))
                common_offer = {
                    'origin': origin, 'departure_scope': 'specified', 'departure_ids': [departure_id],
                    'accommodation_option_id': accommodation_id, 'price_kind': 'indicative',
                    'price_completeness': 'partial', 'availability_status': 'available',
                    'capacity': stock if isinstance(stock, int) and stock > 0 else None,
                    'availability_checked_at': raw.observed_at, 'price_observed_at': raw.observed_at,
                    'booking_url': raw.reference.source_url, 'booking_method': 'source_online_booking',
                    'requires_confirmation': True,
                    'pricing_conditions': 'مجموع ثابت دو مسافر؛ سهم هر نفر تقریبی و قیمت لحظه‌ای است',
                    'extra_attributes': {
                        'room_stock': stock,
                        'room_stock_status': 'counted' if isinstance(stock, int) and stock > 0 else 'unknown_confirm_on_source',
                        'room_stock_label': f'{stock} اتاق باقی مانده' if isinstance(stock, int) and stock > 0 else 'تعداد اتاق اعلام نشده — موجودی در سایت تأیید شود',
                        'cached_party': query.get('passengers', []), 'room_options_status': room_status,
                        'room_options_note': None if cached_rooms else 'سایر اتاق‌ها در سایت',
                        'booking_cta_contract': 'انتخاب اتاق و ادامه رزرو: enabled for priced non-offline row',
                    },
                    **common,
                }
                offers.append(Offer(
                    id=offer_id, tour_id=base, source_offer_id=f'{hotel_source_id}:{room_source_id}',
                    transport_option_id=selected_transport.id, price_lines=_price_lines(
                        offer_id, price, adults, source_id, label=f'مجموع {adults} مسافر'),
                    advertised_price_text=f'{price.get("amount")} {price.get("currencyCode")}', **common_offer,
                ))
                # The public expansion belongs only to the hotel + room used in
                # its request. Do not attach its prices to adjacent room rows.
                expansion = flight_pages.get((hotel_source_id, room_source_id))
                alternatives = _flight_alternatives(expansion)
                selected_delta_baseline = _selected_flight_delta_baseline(
                    alternatives, selected_ids[0], price,
                )
                seen_alternatives = set()
                for alternative in alternatives:
                    alternative_id = clean(alternative.get('id'))
                    if not alternative_id or alternative_id in seen_alternatives:
                        continue
                    seen_alternatives.add(alternative_id)
                    # The selected row is the zero-delta baseline already
                    # represented by the default transport and offer.
                    if alternative_id == selected_ids[0]:
                        continue
                    if not isinstance(alternative.get('remainSeat'), (int, float)) or alternative['remainSeat'] <= 0:
                        rejected['no_alternative_flight_seat'] += 1
                        continue
                    alternative_transport = _transport(
                        base, f'alt:{hotel_source_id}:{room_source_id}:{alternative_id}', alternative, selected_inbound,
                        start, end, query, common, default=False,
                    )
                    delta_price = alternative.get('totalPrice') or {}
                    delta = _signed_delta(delta_price)
                    alternative_transport.extra_attributes.update({
                        'flight_option_kind': 'cached_alternative',
                        'default_flight_offer_id': offer_id,
                        'source_alternative_flight_id': alternative_id,
                        'source_alternative_adult_total_price': alternative.get('adultTotalPrice'),
                        'flight_price_delta': {
                            'amount': delta,
                            'currency': delta_price.get('currencyCode'),
                            'kind': 'signed_delta_from_selected_flight',
                            'usable_as_package_price': False,
                        } if delta is not None else None,
                    })
                    transports.append(alternative_transport)
                    alternative_counts['flight_options'] += 1
                    if delta is None:
                        rejected['invalid_alternative_flight_delta'] += 1
                        alternative_counts['unpriced_options'] += 1
                        continue
                    if selected_delta_baseline is None or _source_currency(delta_price) != _source_currency(price):
                        rejected['alternative_package_total_unverified'] += 1
                        alternative_counts['unpriced_options'] += 1
                        continue
                    package_amount = int(price['amount']) + delta - _signed_delta(selected_delta_baseline)
                    if package_amount <= 0 or package_amount >= 10**10:
                        rejected['invalid_alternative_flight_delta'] += 1
                        alternative_counts['unpriced_options'] += 1
                        continue
                    package_price = {**price, 'amount': package_amount}
                    alternative_offer_id = f'{offer_id}:flight:{alternative_id}'
                    alternative_attrs = dict(common_offer['extra_attributes'])
                    alternative_attrs.update({
                        'flight_option_kind': 'cached_alternative',
                        'default_flight_offer_id': offer_id,
                        'source_alternative_flight_id': alternative_id,
                        'source_alternative_adult_total_price': alternative.get('adultTotalPrice'),
                        'flight_price_delta': {
                            'amount': delta,
                            'currency': delta_price.get('currencyCode'),
                            'kind': 'signed_delta_from_selected_flight',
                            'usable_as_package_price': False,
                        },
                        'package_price_evidence': 'selected_package_total_plus_same_response_signed_flight_delta',
                    })
                    offers.append(Offer(
                        id=alternative_offer_id, tour_id=base,
                        source_offer_id=f'{hotel_source_id}:{room_source_id}:flight:{alternative_id}',
                        transport_option_id=alternative_transport.id,
                        price_lines=_price_lines(alternative_offer_id, package_price, adults, source_id,
                                                label=f'مجموع {adults} مسافر با پرواز جایگزین'),
                        advertised_price_text=f'{package_price.get("amount")} {package_price.get("currencyCode")}',
                        **{**common_offer, 'extra_attributes': alternative_attrs},
                    ))
                    alternative_counts['package_offers'] += 1
    product.currently_offered = bool(offers)
    product.extra_attributes = {
        'qualification': [] if offers else ['no_bookable_price_and_flight_evidence'],
        'rejected_row_counts': {key: value for key, value in rejected.items() if value},
        'alternative_flight_counts': alternative_counts,
        'card_family_id': family, 'card_family_title': f'تور {destination.name} از {origin.name} · {nights} شب',
        'card_family_axes': ['date', 'hotel', 'room', 'flight', 'price'],
        'source_query': {key: value for key, value in query.items() if key != 'searchKey'},
    }
    return NormalizedTourBundle(
        agency=AGENCY, product=product, departures=[departure], hotels=hotels,
        accommodation_options=accommodations, transport_options=transports, offers=offers,
        sources=sources, evidence=evidence,
    )

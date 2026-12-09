"""Whitelist Alibaba's two reviewed dated-offer API families."""
import json
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from html import unescape
from pathlib import Path

VERSION = 'alibaba-api-3'
REVIEWS = json.loads(Path(__file__).with_name('route_reviews.json').read_text())


def text(value):
    return re.sub(r'\s+', ' ', unescape(re.sub(r'<[^>]+>', ' ', value or ''))).strip()


def decimal(value):
    try:
        number = Decimal(str(value))
        return format(number.quantize(Decimal(1)), 'f') if number == number.to_integral() else format(number, 'f')
    except (InvalidOperation, TypeError, ValueError):
        return None


def _dates(value):
    return value.get('data', []) if isinstance(value, dict) else []


def group_record(document):
    rows = document.get('data') if isinstance(document, dict) else None
    if not isinstance(rows, list) or len(rows) != 1:
        raise ValueError('alibaba_group_detail_cardinality')
    row = rows[0]
    attrs = row.get('attributes') or {}
    source_id = str(row.get('id') or '')
    if not source_id or not attrs.get('slug') or not attrs.get('title'):
        raise ValueError('alibaba_group_identity_missing')
    blocks=[]
    tables=[]
    rich_texts=[]
    for block in attrs.get('content') or []:
        kind=block.get('__component')
        if kind=='common.simple-block':
            blocks.append(dict(id=str(block.get('id')),title=text(block.get('title')),text=text(block.get('description'))))
        elif kind=='common.table':
            tables.extend(dict(id=str(item.get('id')),label=text(item.get('key')),value=text(item.get('value')))
                for item in (block.get('firstTable') or [])+(block.get('secondTable') or []))
        elif kind=='common.rich-text':
            html=block.get('content') or ''
            rich_texts.append(dict(id=str(block.get('id')),text=text(html),
                items=[text(item) for item in re.findall(r'<li\b[^>]*>(.*?)</li>',html,flags=re.I|re.S) if text(item)]))
    departures=[]
    for linked in _dates(attrs.get('group_tour_dates')):
        item=linked.get('attributes') or {}
        prices=[]
        for price in item.get('prices') or []:
            components=[]
            for part in price.get('priceItem') or []:
                currency={'rial':'IRR','dollar':'USD','euro':'EUR'}.get(str(part.get('currency')).lower())
                amount=decimal(part.get('price'))
                if currency and amount is not None:
                    components.append(dict(id=str(part.get('id')),amount=amount,currency=currency))
            prices.append(dict(id=str(price.get('id')),label=text(price.get('title')),
                key=str(price.get('key') or ''),age_min=price.get('startRange'),age_max=price.get('endRange'),
                position=price.get('position'),components=components))
        departures.append(dict(id=str(linked.get('id')),start=item.get('start'),end=item.get('end'),
            capacity=item.get('capacity'),prices=prices,
            published_at=item.get('publishedAt'),updated_at=item.get('updatedAt')))
    destinations=[]
    for linked in _dates(attrs.get('group_tour_destinations')):
        item=linked.get('attributes') or {}
        if item.get('value'):destinations.append(dict(id=str(linked.get('id')),name=text(item['value']),key=item.get('key')))
    categories=[]
    for linked in _dates(attrs.get('group_tour_categories')):
        item=linked.get('attributes') or {}
        if item.get('slug'):categories.append(dict(name=text(item.get('name')),slug=item['slug']))
    review=REVIEWS.get(source_id)
    return dict(version=VERSION,family='group',source_id=source_id,slug=attrs['slug'],title=text(attrs['title']),
        description=text(attrs.get('description')),card_description=text(attrs.get('cardDescription')),
        stay_description=text(attrs.get('stayDescription')),meal_description=text(attrs.get('meals')),
        transport_type=attrs.get('transportType'),transport_description=text(attrs.get('transportDescription')),
        source_duration=attrs.get('duration'),tour_type=attrs.get('type'),capacity=attrs.get('capacity'),
        published_at=attrs.get('publishedAt'),updated_at=attrs.get('updatedAt'),
        sidebar={k:v for k,v in (attrs.get('sidebar') or {}).items() if k in {'description','title','price','currency','priceDescription'}},
        program=blocks,tables=tables,rich_texts=rich_texts,departures=departures,destinations=destinations,categories=categories,
        review=review,review_status='reviewed' if review and review.get('program_ids')==[int(x['id']) for x in blocks] else 'source_changed')


def package_context(chunk, result):
    first=(chunk.get('result') or {}) if isinstance(chunk,dict) else {}
    available=first.get('availableSearch') or {}
    detail=available.get('availableSearchDetail') or {}
    body=(result.get('result') or {}) if isinstance(result,dict) else {}
    items=body.get('plpItems') or []
    if not body.get('isFinished') or not items:
        raise ValueError('alibaba_package_search_not_complete')
    start=str(body.get('from') or available.get('from') or '')[:10]
    end=str(body.get('to') or available.get('to') or '')[:10]
    try:
        if date.fromisoformat(end)<date.fromisoformat(start):raise ValueError
    except ValueError:raise ValueError('alibaba_package_dates_invalid') from None
    return dict(origin_slug=available.get('origin'),destination_slug=available.get('destination'),
        origin_name=text(detail.get('originText')),destination_name=text(detail.get('destinationText')),
        start=start,end=end,nights=detail.get('nights'),party=available.get('rooms'),
        expiration=body.get('resultExpiration'),expiration_seconds=body.get('resultExpirationSeconds'),
        chunk_has_result=available.get('hasResult'),result_has_result=body.get('hasResult'),
        result_error_code=(body.get('error') or {}).get('errorCode'),
        total_count=body.get('totalResultCount'),items=items)


def package_record(context,item):
    hotels=item.get('hotels') or []
    selected=item.get('selectedAccommodations') or {}
    if not item.get('id'):raise ValueError('package_item_identity_missing')
    if len(hotels)!=1 or not hotels[0].get('id'):raise ValueError('package_hotel_identity_unknown')
    if not selected.get('id'):raise ValueError('package_selection_missing')
    if not selected.get('rooms'):raise ValueError('package_rooms_missing')
    person_price=decimal(item.get('personPrice'))
    if person_price is None or Decimal(person_price)<=0:raise ValueError('package_person_price_missing')
    hotel=hotels[0]
    rooms=[]
    for room in selected.get('rooms') or []:
        rooms.append({k:room.get(k) for k in ('name','room','roomNo','boardCode','board')})
    return dict(version=VERSION,family='package',source_id=str(item['id']),search={k:context.get(k) for k in
        ('origin_slug','destination_slug','origin_name','destination_name','source_origin_name',
            'source_destination_name','start','end','nights','party','expiration','expiration_seconds',
            'chunk_has_result','result_has_result','result_error_code')},
        hotel={k:hotel.get(k) for k in ('id','name','englishName','city','star','address','imageURL','category')},
        selection_id=str(selected['id']),provider_id=item.get('providerId'),rooms=rooms,
        person_price=person_price,total_price=decimal(item.get('totalPrice')),
        price_guaranteed=item.get('isPriceGuaranteed'),transportation=[{k:x.get(k) for k in
            ('transportationType','personPrice','totalPrice','info')} for x in item.get('transportationTypes') or []])

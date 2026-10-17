"""Narvan card/product DOM digestion with source-group ownership."""
import hashlib
import json
import re
from urllib.parse import parse_qs,urljoin,urlsplit

from travel_crawlers.core.html import Document, Node

from .scope import canonical, category_url, tour_url

VERSION='narvan-dom-5'


def text(node):
    return node.text(skip=('script','style','noscript')) if node else ''


def _class(node):
    return str(node.attrs.get('class','')).split() if node else []


def _post_id(node):
    return next((part[5:] for part in _class(node) if re.fullmatch(r'post-\d+',part)),None)


def _date_fragment(value):
    hit=re.search(r'(?<!\d)(?:[۰-۹\d]{1,2}\s*(?:تا\s*[۰-۹\d]{1,2}\s*)?(?:فروردین|اردیبهشت|خرداد|تیر|مرداد|شهریور|مهر|آبان|آذر|دی|بهمن|اسفند)(?:\s*تا\s*[۰-۹\d]{1,2}\s*(?:فروردین|اردیبهشت|خرداد|تیر|مرداد|شهریور|مهر|آبان|آذر|دی|بهمن|اسفند))?\s*[۰-۹\d]{4})',value)
    return hit[0] if hit else None


def listing(html,url,family):
    root=Document(html).root
    selector='.e-loop-item.product' if family=='domestic' else 'article.elementor-element-f764766'
    nodes=root.all(selector)
    records={}
    for ordinal,node in enumerate(nodes):
        anchor=node.one('h2 a') if family=='domestic' else node.one('a[href]')
        target=tour_url(anchor.attrs.get('href','')) if anchor else None
        if not target or (family=='international') != ('/international/' in target):
            raise ValueError('narvan_listing_card_identity_drift')
        title=text(node.one('h2')) if family=='domestic' else text(node.one('h3'))
        if not title:
            raise ValueError('narvan_listing_title_drift')
        identity='post-'+_post_id(node) if family=='domestic' else 'url:'+target.split('://',1)[1]
        if identity=='post-None':
            raise ValueError('narvan_listing_post_id_drift')
        body=text(node)
        row=records.get(target)
        if row:
            if row['id']!=identity:
                raise ValueError('narvan_duplicate_card_conflict')
            row['rendered_count']+=1
            variant={'title':title[:250],'date_text':_date_fragment(body),'card_text':body[:1200],
                'selector':f'{selector}[{ordinal}]'}
            if variant['date_text'] not in [v['date_text'] for v in row['display_variants']]:
                row['display_variants'].append(variant)
            continue
        variant={'title':title[:250],'date_text':_date_fragment(body),'card_text':body[:1200],
            'selector':f'{selector}[{ordinal}]'}
        records[target]=dict(id=identity,url=target,family=family,title=title[:250],
            date_text=_date_fragment(body),card_text=body[:1200],
            stock='outofstock' if 'outofstock' in _class(node) else 'instock' if 'instock' in _class(node) else 'unknown',
            sold_out='تکمیل ظرفیت' in body,selector=f'{selector}[{ordinal}]',rendered_count=1,
            display_variants=[variant])
        if len(records)>300:
            raise ValueError('narvan_listing_candidate_limit')
    if not nodes or not records:
        raise ValueError('narvan_listing_markup_drift')
    return list(records.values())


def category_listing(html,url):
    """Parse the observed WooCommerce category grid and its own pagination."""
    if not category_url(url):raise ValueError('narvan_category_scope')
    root=Document(html).root
    nodes=root.all('li.product')
    if not nodes:raise ValueError('narvan_category_card_markup_drift')
    records={}
    for ordinal,node in enumerate(nodes):
        anchor=node.one('a.woocommerce-loop-product__link') or node.one('a[href]')
        target=tour_url(anchor.attrs.get('href','')) if anchor else None
        identity=_post_id(node)
        title=text(node.one('h2.woocommerce-loop-product__title')) or text(node.one('h2'))
        if not target or not identity or not title:
            raise ValueError('narvan_category_card_identity_drift')
        if target in records and records[target]['id']!='post-'+identity:
            raise ValueError('narvan_category_duplicate_identity_conflict')
        body=text(node)
        records[target]=dict(id='post-'+identity,url=target,family='domestic',title=title[:250],
            date_text=_date_fragment(body),card_text=body[:1200],
            stock='outofstock' if 'outofstock' in _class(node) else 'instock' if 'instock' in _class(node) else 'unknown',
            sold_out='تکمیل ظرفیت' in body,selector=f'li.product[{ordinal}]',rendered_count=1,
            display_variants=[{'title':title[:250],'date_text':_date_fragment(body),
                'card_text':body[:1200],'selector':f'li.product[{ordinal}]'}])
        if len(records)>100:raise ValueError('narvan_category_card_limit')
    links=set()
    slug=url.split('/')[3]
    for node in root.all('a.page-numbers'):
        raw=canonical(node.attrs.get('href',''))
        if raw and re.fullmatch(rf'https://narvanecotour\.com/{re.escape(slug)}/page/[1-9][0-9]*/',raw):
            page=category_url(raw)
            if not page:raise ValueError('narvan_category_page_limit')
            links.add(page)
    return list(records.values()),sorted(links)


def _program(root):
    days=[]
    for ordinal,item in enumerate(root.all('.jet-listing-grid__item')):
        heading=item.one('h3.jet-listing-dynamic-field__content')
        if not heading:
            continue
        parts=[text(node)[:12000] for node in item.all('.jet-listing-dynamic-field__content') if node is not heading and text(node)]
        if not parts:
            continue
        days.append(dict(heading=text(heading)[:250],parts=parts[:8],
            text='\n'.join(parts)[:16000],selector=f'.jet-listing-grid__item[{ordinal}]'))
        if len(days)>45:
            raise ValueError('narvan_program_day_limit')
    return days


def _calendar(root):
    calendars=[]
    event_count=0
    month_keys='january february march april may june july august september october november december'.split()
    for ordinal,widget in enumerate(root.all('.ee-calendar')):
        if ordinal>=4:raise ValueError('narvan_calendar_widget_limit')
        owner=widget.closest('.elementor-widget-ee-calendar')
        settings_raw=owner.attrs.get('data-settings','') if owner else ''
        if len(settings_raw)>10000:raise ValueError('narvan_calendar_settings_limit')
        try:settings=json.loads(settings_raw) if settings_raw else {}
        except (TypeError,ValueError):settings={}
        labels={str(i):str(settings.get('month_'+key,''))[:40]
            for i,key in enumerate(month_keys,1) if settings.get('month_'+key)}
        source_events=widget.all('.ee-calendar-event')
        event_count+=len(source_events)
        if event_count>45:raise ValueError('narvan_calendar_day_limit')
        if source_events:
            events=[dict(start=event.attrs.get('data-start','')[:10],
                end=event.attrs.get('data-end','')[:10],label=text(event)[:50])
                for event in source_events]
            calendars.append(dict(month_labels=labels,events=events,
                selector=f'.ee-calendar[{ordinal}]'))
            continue
        month=text(widget.one('.ee-calendar__controls__month'))[:60]
        marked=widget.all('.ee-calendar__day--event')
        event_count+=len(marked)
        if event_count>45:raise ValueError('narvan_calendar_day_limit')
        days=[]
        for cell in marked:
            if 'ee-calendar__day--adjacent' in _class(cell):continue
            key=next((part.removeprefix('calendar-day-') for part in _class(cell)
                if re.fullmatch(r'calendar-day-\d{4}-\d{2}-\d{2}',part)),None)
            days.append(dict(day=text(cell.one('.day-contents'))[:3],css_key=key))
        if days:calendars.append(dict(month=month,days=days,selector=f'.ee-calendar[{ordinal}]'))
    return calendars


def _map_places(root):
    places=[]
    for icon in root.all('svg.e-fas-map-marked-alt'):
        group=icon.closest('.e-con')
        place=text(group.one('.elementor-widget-icon-box .elementor-icon-box-description')) if group else ''
        if place and place not in places:places.append(place[:100])
        if len(places)>4:raise ValueError('narvan_map_place_limit')
    return places


def _inquiry_action(root):
    actions=[]
    for anchor in root.all('a.elementor-button'):
        if text(anchor.one('.elementor-button-text'))!='شروع سفر':continue
        parts=urlsplit(anchor.attrs.get('href',''))
        if parts.scheme=='https' and parts.hostname in {'t.me','telegram.me'} and parts.path.startswith('/'):
            actions.append(dict(kind='telegram_inquiry',label='شروع سفر',selector='a.elementor-button'))
    return actions[0] if len(actions)==1 else None


def _registration(root,doc,url,family,source_id):
    """Keep the tour/footer relationship, never the public contact identifier."""
    owned=[]
    for anchor in root.all('a.elementor-button[href]'):
        if text(anchor.one('.elementor-button-text'))!='شروع سفر':continue
        if 'disabled' in _class(anchor) or anchor.attrs.get('aria-disabled')=='true':continue
        href=anchor.attrs['href'];parts=urlsplit(urljoin(url,href))
        if (parts.scheme=='https' and parts.hostname in {'t.me','telegram.me'}
                and parts.path.startswith('/') and not parts.query):
            owned.append(('telegram',href))
        elif (source_id and parts.scheme=='https' and parts.hostname=='narvanecotour.com'
                and parts.path in {'','/',urlsplit(url).path}
                and parse_qs(parts.query).get('add-to-cart')==[source_id]
                and set(parse_qs(parts.query))<={'add-to-cart','quantity','e-redirect'}):
            owned.append(('source_cart',href))
    if len(owned)!=1:return dict(kind='ambiguous' if owned else 'absent',channel_match=False)
    kind,href=owned[0]
    if kind=='source_cart':
        return dict(kind=kind,channel_match=False,selector='a.elementor-button')
    label='ثبت نام تور داخلی (تلگرام)' if family=='domestic' else 'ثبت نام تور خارجی (تلگرام)'
    declarations=[a for a in doc.all('footer a[href]') if label in text(a)]
    matched=len(declarations)==1 and declarations[0].attrs.get('href')==href
    return dict(kind='telegram',channel_match=bool(matched),channel='telegram',
        declaration_label=label if matched else None,
        selector='a.elementor-button + footer a[href]')


def _person_capacity(root):
    claims=[]
    for node in root.all('.elementor-widget-text-editor'):
        value=text(node)
        hit=re.search(r'حداکثر\s+ظرفیت\s*[:：]?\s*([۰-۹٠-٩\d]+)\s*نفر',value)
        if hit:claims.append(hit[0][:100])
    if len(claims)>3:raise ValueError('narvan_capacity_claim_limit')
    return claims


def _hotel_headings(root):
    headings=[]
    for node in root.all('h2,h3,h4,h5'):
        value=text(node)
        if re.search(r'(?:هتل|کروز)\s*[0-9۰-۹]\s*ستاره\s+\S',value):
            headings.append(value[:220])
        if len(headings)>12:raise ValueError('narvan_hotel_heading_limit')
    return headings


def detail(html,url,family):
    doc=Document(html).root
    root=doc.one('[data-elementor-type="product"]') if family=='domestic' else doc
    if not root:
        raise ValueError('narvan_detail_product_markup_drift')
    title=text(root.one('h1'))
    if not title:
        raise ValueError('narvan_detail_heading_drift')
    source_id=_post_id(root) if family=='domestic' else None
    if family=='domestic' and not source_id:
        raise ValueError('narvan_detail_post_id_drift')
    meta={n.attrs.get('property'):n.attrs.get('content') for n in doc.all('meta[property]')
        if n.attrs.get('property','').startswith('product:')}
    form=root.one('form.cart') if family=='domestic' else None
    button=form.one('button.single_add_to_cart_button') if form else None
    quantity=form.one('input[name="quantity"]') if form else None
    action=canonical(form.attrs.get('action',''),url) if form else None
    cart=bool(form and button and action==canonical(url) and button.attrs.get('name')=='add-to-cart'
        and button.attrs.get('value')==source_id and 'disabled' not in button.attrs)
    registration=_registration(root,doc,url,family,source_id)
    if registration['kind']=='source_cart' and family=='domestic' and 'outofstock' not in _class(root):
        cart=True
    top=[text(n)[:350] for n in root.all('.elementor-image-box-content') if text(n)][:18]
    facts=[text(n)[:500] for n in root.all('.elementor-icon-box-content') if text(n)][:30]
    services=[]
    for ordinal,item in enumerate(root.all('.jet-listing-grid__item')):
        if item.one('h3.jet-listing-dynamic-field__content'):
            continue
        values=[text(n)[:600] for n in item.all('.jet-listing-dynamic-field__content') if text(n)]
        if values:
            services.append(dict(values=values[:8],selector=f'.jet-listing-grid__item[{ordinal}]'))
        if len(services)>60:
            raise ValueError('narvan_service_limit')
    days=_program(root)
    image=root.one('img[src]')
    image_url=canonical(image.attrs.get('src',''),url) if image else None
    if image_url and '/wp-content/uploads/' not in image_url:
        image_url=None
    return dict(version=VERSION,url=canonical(url),family=family,source_id=source_id,title=title[:300],
        page_title=text(doc.one('title'))[:300],top=top,facts=facts,services=services,
        program=days,calendar=_calendar(root),map_places=_map_places(root),
        inquiry_action=_inquiry_action(root),registration=registration,
        person_capacity=_person_capacity(root),
        product_tags=[tag for tag in ('product-type-simple','virtual','product_tag-not-done','product_tag-salable')
            if tag in _class(root)],hotel_headings=_hotel_headings(root),
        stock='outofstock' if 'outofstock' in _class(root) else 'instock' if 'instock' in _class(root) else 'unknown',
        purchasable='purchasable' in _class(root),cart_enabled=cart,
        quantity_label=quantity.attrs.get('aria-label') if quantity else None,
        product_meta={k:v for k,v in meta.items() if k in {'product:price:amount','product:price:currency','product:availability','product:retailer_item_id'}},
        image_url=image_url,source_sha256=hashlib.sha256(html.encode()).hexdigest())

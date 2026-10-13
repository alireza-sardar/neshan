"""Source-scoped public HTML extraction; forms and testimonials are never archived."""
import hashlib
import re

from travel_crawlers.core.html import Document, Node

from .scope import link, tour_id

VERSION = 'arand-dom-3'
MAX_TEXT = 16000


def text(node):
    return node.text(skip=('script', 'style', 'noscript')) if node else ''


def children(node, tags=None):
    return [c for c in node.children if isinstance(c, Node) and (tags is None or c.tag in tags)] if node else []


def listing(html, url, category):
    root = Document(html).root
    cards = []
    for ordinal, node in enumerate(root.all('#moreInfo .trippack')):
        links = [v for a in node.all('a[href]') if (v := link(a.attrs.get('href'), url)) and tour_id(v)]
        ids = {tour_id(v) for v in links}
        if len(ids) != 1:
            raise ValueError('listing_card_identity_drift')
        identity = ids.pop()
        title = text(node.one('h2 a')) or text(node.one('h2'))
        date = text(node.one('.pic_date span'))
        cards.append(dict(id=identity, url=links[0], title=title[:200], date=date[:80],
            text=text(node)[:1000], category=category, selector=f'#moreInfo .trippack[{ordinal}]'))
        if len(cards) > 500:
            raise ValueError('listing_candidate_limit')
    if not cards and not any(s in text(root) for s in ('توری یافت نشد', 'توری برای اجرا وجود ندارد', 'نتیجه ای یافت نشد')):
        raise ValueError('listing_markup_drift')
    return cards


def _glance(root):
    rows = []
    box = root.one('#glance_tour #glc_box')
    if not box:
        return rows
    for i, row in enumerate(children(box, {'div'})):
        label = text(row.one('b'))
        values = [c for c in children(row, {'div'})]
        value = text(values[0]) if values else ''
        if label:
            rows.append(dict(label=label[:120], value=value[:3000], selector=f'#glance_tour #glc_box > div[{i}]'))
    return rows


def _program(root):
    days = []
    for i, node in enumerate(root.all('.itinerary .eachday')[:60]):
        daily = node.one('.daily')
        parts = []
        for j, part in enumerate(children(daily)):
            if part.tag == 'p' or part.attrs.get('id') == 'dred':
                value = text(part)[:MAX_TEXT]
                if value:
                    parts.append(dict(kind='narrative' if part.tag == 'p' else 'walking_note',
                        text=value, selector=f'.itinerary .eachday[{i}] .daily[{j}]'))
        dishes = [dict(kind='meals_and_stay', text=text(part)[:MAX_TEXT],
            selector=f'.itinerary .eachday[{i}] .dish[{j}]')
            for j, part in enumerate(node.all('.dish')[:20]) if text(part)]
        days.append(dict(day=text(node.one('.circleon i')), date=text(node.one('.whichDay'))[:120],
            text='\n'.join(x['text'] for x in parts)[:MAX_TEXT], parts=parts,
            meals_and_stay=dishes,
            selector=f'.itinerary .eachday[{i}]'))
    return days


def _stays(root):
    section = root.one('.tableres2')
    if not section:
        return []
    rows = []
    for i, row in enumerate(section.all('table tr')[:65]):
        cells = children(row, {'td', 'th'})
        values = [text(c)[:600] for c in cells]
        if values:
            rows.append(dict(values=values, selector=f'.tableres2 table tr[{i}]'))
    return rows


def _price_groups(root):
    """Retain each authored accommodation/rate table as one bounded group.

    Only public text is captured. Third-party hotel links can contain tracking
    parameters, so the anchor labels are retained without their hrefs.
    """
    groups = []
    primary = root.one('#tb_hotel')
    if primary:
        first = primary.one('.tb_first')
        rates = []
        for i, node in enumerate(children(first, {'div'})[:12]):
            cells = children(node, {'div'})
            if len(cells) >= 2:
                rates.append(dict(label=text(cells[0])[:120], value=text(cells[1])[:240],
                                  selector=f'#tb_hotel .tb_first > div[{i}]'))
        stays = []
        table = primary.one('.tb_second table')
        for i, row in enumerate(table.all('tr')[:30] if table else []):
            cells = children(row, {'td'})
            if len(cells) == 3 and text(cells[0]) != 'نام اقامتگاه':
                stays.append(dict(name=text(cells[0])[:200], city=text(cells[1])[:120],
                                  nights=text(cells[2])[:40],
                                  selector=f'#tb_hotel .tb_second tr[{i}]'))
        note = text(primary)
        airfare = re.search(r'قیمت\s+بلیط\s+هواپیما.{0,100}?(?:می[\s\u200c]*باشد|است)', note)
        groups.append(dict(kind='primary', label=(text(primary.one('.table_txt span')) or
                            text(primary.one('.table_txt')))[:200], rates=rates, stays=stays,
                           airfare_note=airfare[0][:200] if airfare else None,
                           selector='#tb_hotel'))
    for table_no, table in enumerate(root.all('.tourtable table')[:8]):
        rows = table.all('tr')[:12]
        if not rows:
            continue
        header = [text(c)[:120] for c in children(rows[0], {'td', 'th'})]
        if len(header) < 4 or 'نوع تور' not in header[0] or 'هتل' not in header[1]:
            continue
        for row_no, row in enumerate(rows[1:], 1):
            cells = children(row, {'td'})
            if len(cells) != len(header):
                continue
            names = [text(a)[:200] for a in cells[1].all('a')[:20] if text(a)]
            # Unlinked names may be plain table text; retain the entire cell as
            # one name only when no ordered anchors are present.
            if not names and text(cells[1]):
                names = [text(cells[1])[:200]]
            groups.append(dict(kind='alternative', label=text(cells[0])[:120],
                rates=[dict(label=header[i], value=text(cells[i])[:240],
                            selector=f'.tourtable table[{table_no}] tr[{row_no}] td[{i}]')
                       for i in range(2, len(header))],
                stays=[dict(name=name, city=None, nights=None,
                            selector=f'.tourtable table[{table_no}] tr[{row_no}] td[1]')
                       for name in names], airfare_note=None,
                selector=f'.tourtable table[{table_no}] tr[{row_no}]'))
            if len(groups) > 12:
                raise ValueError('price_group_limit')
    return groups


def detail(html, url):
    root = Document(html).root
    article = root.one('article.tour')
    if not article or not article.one('#top_trip h1'):
        raise ValueError('detail_markup_drift')
    identity = tour_id(url)
    code = text(article.one('#top_trip .trip_day'))
    if not identity or not re.search(rf'(?<!\d){re.escape(identity)}(?!\d)', code):
        raise ValueError('detail_source_identity_drift')
    form = article.one('#information_form')
    select = form.one('#p_select') if form else None
    action = link(form.attrs.get('action', ''), url, booking=True) if form else None
    options = []
    if select:
        for option in select.all('option')[:20]:
            value = option.attrs.get('value', '')
            if value in {'0', '1', '2', '3', '4', '5'}:
                options.append(dict(value=value, text=text(option)[:120], disabled='disabled' in option.attrs))
    submit = form.all('button[type="submit"],input[type="submit"]') if form else []
    enabled = bool(action and action.endswith('id=' + identity) and select and 'disabled' not in select.attrs
        and any(o['value'] in {'1', '2', '3'} and not o['disabled'] for o in options)
        and any('disabled' not in n.attrs for n in submit))
    sections = []
    for selector in ['#attract', '.some', '.needed']:
        for i, node in enumerate(article.all(selector)[:8]):
            value = text(node)
            if not any(s in value for s in ('شماره شبا', 'شماره کارت', 'شماره حساب')):
                sections.append(dict(selector=f'{selector}[{i}]', text=value[:MAX_TEXT]))
    return dict(version=VERSION, source_id=identity, source_url=url,
        title=text(article.one('#top_trip h1'))[:300], page_title=text(root.one('title'))[:300],
        subtitle=text(article.one('#top_trip .sub_h'))[:600], top_status=text(article.one('#top_trip .fee_date'))[:1000],
        glance=_glance(article), program=_program(article), stay_rows=_stays(article),
        price_groups=_price_groups(article), sections=sections,
        booking=dict(action=action, enabled=enabled, choices=options,
            per_person=text(form.one('#cspan_show'))[:300] if form else ''),
        source_sha256=hashlib.sha256(html.encode()).hexdigest())

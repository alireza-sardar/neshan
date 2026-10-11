"""Source HTML facts without a browser. Selectors mirror the observed templates."""

import html
import json
import re
from html.parser import HTMLParser
from urllib.parse import urljoin as _urljoin, urlsplit, urlunsplit, quote

from travel_crawlers.core.serialization import SECRET, redact, safe_url
from .http import SourceError

def urljoin(base, value):
    # Match browser URL serialization, preserving existing %-encoded source URLs.
    p = urlsplit(_urljoin(base,value))
    return urlunsplit((p.scheme,p.netloc,quote(p.path or ("/" if p.scheme in {"http","https"} and p.netloc else ""),safe="/%:@!$&'()*+,;=-._~[]"),quote(p.query,safe="%/?@!$&'()*+,;=:-._~"),quote(p.fragment,safe="%/?@!$&'()*+,;=:-._~")))


VOID = set("area base br col embed hr img input link meta param source track wbr".split())


class Node:
    def __init__(self, tag="root", attrs=(), parent=None):
        self.tag, self.attrs, self.parent, self.children = tag, dict(attrs), parent, []

    def walk(self):
        for child in self.children:
            if isinstance(child, Node):
                yield child
                yield from child.walk()

    def matches(self, pattern):
        attrs = re.findall(r'\[([\w-]+)(?:(\^=|\*=|=)["\']?([^"\']*?)["\']?)?\]', pattern)
        pattern = re.sub(r'\[[^]]+\]', '', pattern)
        tag = re.match(r'^[\w*-]+', pattern)
        if tag and tag[0] != '*' and self.tag != tag[0]:
            return False
        for op, value in re.findall(r'([.#])([\w-]+)', pattern):
            if op == '#' and self.attrs.get('id') != value:
                return False
            if op == '.' and value not in (self.attrs.get('class') or '').split():
                return False
        for key, op, value in attrs:
            actual = self.attrs.get(key)
            if actual is None:
                return False
            if op == '=' and actual != value or op == '^=' and not actual.startswith(value) or op == '*=' and value not in actual:
                return False
        return True

    def closest(self, pattern):
        current = self
        while current:
            if any(current.matches(p.strip()) for p in pattern.split(',')):
                return current
            current = current.parent
        return None

    def all(self, selector):
        patterns = [p.strip().split() for p in selector.split(',')]
        result = []
        for node in self.walk():
            for parts in patterns:
                if not node.matches(parts[-1]):
                    continue
                ancestor, i = node.parent, len(parts)-2
                while ancestor and i >= 0:
                    if ancestor.matches(parts[i]):
                        i -= 1
                    ancestor = ancestor.parent
                if i < 0:
                    result.append(node)
                    break
        return result

    def one(self, selector):
        return next(iter(self.all(selector)), None)

    def text(self, skip=()):
        def parts(node):
            for child in node.children:
                if isinstance(child, str):
                    yield child
                elif child.tag not in skip and not any(child.matches(p) for p in skip):
                    yield from parts(child)
        return re.sub(r'\s+', ' ', ''.join(parts(self))).strip()

    def raw_text(self):
        return ''.join(c if isinstance(c,str) else c.raw_text() for c in self.children)

    def serialize(self, *, sanitize=False):
        if sanitize and self.tag == 'script' and not self.attrs.get('src'):
            return ''
        attrs = dict(self.attrs)
        if sanitize:
            attrs = {k: ('<redacted>' if SECRET.search(k) else v) for k, v in attrs.items()
                     if not k.startswith('on') and k != 'srcdoc' and not
                     (k in {'src', 'href'} and str(v).lower().startswith('javascript:'))}
            if self.tag == 'input':
                attrs.pop('value', None)
        opening = '<'+self.tag+''.join(' '+k+'="'+html.escape(v or '', quote=True)+'"' for k,v in attrs.items())+'>'
        children = '' if sanitize and self.tag in {'script', 'textarea'} else ''.join(
            html.escape(c, quote=False) if isinstance(c, str) else c.serialize(sanitize=sanitize) for c in self.children)
        return opening+children+('' if self.tag in VOID else '</'+self.tag+'>') if self.tag != 'root' else children


class Document(HTMLParser):
    def __init__(self, body):
        super().__init__(convert_charrefs=True)
        self.root = Node()
        self.stack, self.count = [self.root], 0
        self.feed(body)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.count += 1
        if self.count > 100000 or len(self.stack) > 150:
            raise SourceError('html_structure_limit')
        # Browser optional-end-tag behavior used by list/table content.
        if tag in {'li', 'p', 'tr', 'td', 'th', 'option'} and self.stack[-1].tag == tag:
            self.stack.pop()
        node = Node(tag, [(k, v or '') for k,v in attrs], self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def text(node):
    return node.text() if node else ''


def attr(node, name, default=''):
    return node.attrs.get(name, default) if node else default


def links(root, url):
    return [{"url": safe_url(urljoin(url, n.attrs['href'])), "text": text(n)} for n in root.all('a[href]')]


def unit(node):
    display = text(node)
    evidence = [{"kind": "text", "value": u, "unit": u} for u in ['تومان','ریال','یورو','دلار','درهم'] if u in display]
    if node and node.one('.icon-toman'):
        evidence.append({"kind":"icon", "value":"icon-toman", "unit":"تومان"})
    units = {e['unit'] for e in evidence}
    return {"unit": next(iter(units)) if len(units)==1 else None, "unit_evidence": evidence, "unit_conflict": len(units)>1}


def price(node):
    value = node.one('.value')
    return {"label": text(node.one('.customTitle')), "amount_text": text(node.one('strong')),
            "display": text(value), **unit(value)}


def cards(root, url, *, fragment=False):
    listing = root if fragment else root.one('#tour-list-container')
    if listing is None:
        return []
    result = []
    for i,n in enumerate(listing.all('.tourPackageItem')):
        ticket = attr(n.one('.lmst-ticket'), 'class')
        package = re.search(r'(?:^|\s)(\d+)(?:\s|$)', ticket)
        enabled = lambda x: 'disabled' not in attr(x, 'class').split() and 'disabled' not in x.attrs and attr(x, 'aria-disabled') != 'true'
        result.append({"section": 0, "ordinal": i, "package_id": package[1] if package else None,
            "title": text(n.one('.packageInfoList .customTitle,h3.customTitle')), "subtitle": text(n.one('.subTitlePackage')),
            "text": text(n), "attributes": redact(n.attrs), "excluded": False, "visible": True,
            "links": [{**l, "enabled": enabled(a)} for a,l in zip(n.all('a[href]'),links(n,url))],
            "controls": [{"text":text(b),"attributes":redact(b.attrs),"enabled":enabled(b)} for b in n.all('button[data-bs-target],[data-tag-ids]')],
            "images": [{"url":urljoin(url,attr(im,'data-src') or attr(im,'src')), "alt":attr(im,'alt')} for im in n.all('img')],
            "duration":text(n.one('.daynights')), "accommodation":text(n.one('.airline-hotel')),
            "tags":[text(t) for t in n.all('.packageTagItem')], "prices":[price(p) for p in n.all('.lmsttl-price')]})
    return result


def category(body, url, *, fragment=False):
    doc = Document(body).root
    values = cards(doc,url,fragment=fragment)
    empty = any('نتیجه ای یافت نشد' in text(a) or 'نتیجه‌ای یافت نشد' in text(a) for a in doc.all('.alert'))
    if not values and not empty:
        raise SourceError('category_markup_drift')
    return doc, values, {"category_id":attr(doc.one('#categoryId'),'value') or None,
                        "explicit_empty":empty,
                        "origins":[{"code":attr(n,'data-code'), "source_text":attr(n,'data-text')} for n in doc.all('.js-source-city-btn')]}


def snapshot(body, url):
    doc = Document(body).root
    selector = lambda n: n.tag+('#'+n.attrs['id'] if n.attrs.get('id') else '')+''.join('.'+c for c in attr(n,'class').split()[:4])
    region = lambda n: 'footer' if n.closest('footer') else 'navigation' if n.closest('header,nav') else 'content'
    jsonld = []
    for n in doc.all('script[type="application/ld+json"]'):
        try: jsonld.append(json.loads(n.raw_text()))
        except ValueError: jsonld.append({'_invalid_json':True})
    metas = [{'name':attr(n,'name') or attr(n,'property') or attr(n,'itemprop'), 'content':attr(n,'content')} for n in doc.all('meta') if attr(n,'name') or attr(n,'property') or attr(n,'itemprop')]
    sections = doc.all('[id^="secBlock-"],article,main,.tours-item-page,.entry-content,.block_faqs,.blog-text,.blog-content,.page-content,.tour-description')
    sections = [n for n in sections if not (n.parent and n.parent.closest('[id^="secBlock-"],article,main,.tours-item-page'))]
    tables = [{'selector':selector(n), 'caption':text(n.one('caption')), 'headers':[text(x) for x in n.all('thead th')],
               'rows':[[{'text':text(c),'colspan':int(attr(c,'colspan','1')),'rowspan':int(attr(c,'rowspan','1')),'links':links(c,url)} for c in r.all('th,td')] for r in n.all('tr')]} for n in doc.all('table')]
    forms = [{'id':attr(f,'id'), 'selector':selector(f), 'method':attr(f,'method','get').lower(), 'action':urljoin(url,attr(f,'action') or url),
              'fields':[{'tag':n.tag,'type':attr(n,'type') or {'input':'text','button':'submit','select':'select-one','textarea':'textarea'}.get(n.tag,''),'name':attr(n,'name'),'id':attr(n,'id'),'placeholder':attr(n,'placeholder'),
                         'required':'required' in n.attrs,'disabled':'disabled' in n.attrs,
                         'min':n.attrs.get('min'),'max':n.attrs.get('max'),'pattern':n.attrs.get('pattern'),
                         **({'label':text(n)} if n.tag=='button' else {}),
                         **({'options':[{'text':text(o),'value':attr(o,'value') or text(o)} for o in n.all('option')]} if n.tag=='select' else {}),
                         **({'value':n.attrs.get('value')} if attr(f,'id') in {'tour-filter-form','hotel-price-filter-form','search_flight_form','search_hotel_form'} and not SECRET.search(attr(n,'name')) else {})}
                        for n in f.all('input,select,textarea,button')]} for f in doc.all('form')]
    for form in forms:
        for field in form['fields']:
            if field['tag']=='button':
                field.pop('placeholder',None);field.pop('required',None)
            elif field['tag']=='select': field.pop('placeholder',None)
    packages = []
    for info in doc.all('.packageInfoList'):
        parent = info.closest('.tourPackageItem,.lmst-ticket,[class*="customTours"],.card') or info.parent
        if not text(info.one('.customTitle')): continue
        packages.append({'title':text(info.one('.customTitle')),'subtitle':text(info.one('.subTitlePackage')),
            'text':text(parent),'links':links(parent,url),'selector':selector(parent),
            'departure':parent.attrs.get('data-pkg-source'),'airlines':[attr(n,'alt') for n in parent.all('.airline-pic')],
            'accommodation':text(info.one('.airline-hotel')),'duration':text(info.one('.daynights')),
            'tags':[text(n) for n in parent.all('.packageTagItem')],'prices':[price(n) for n in parent.all('.lmsttl-price')]})
    stats = {'elements':0,'tags':{},'classes':{}}
    for n in doc.walk():
        stats['elements']+=1;stats['tags'][n.tag]=stats['tags'].get(n.tag,0)+1
        for c in attr(n,'class').split(): stats['classes'][c]=stats['classes'].get(c,0)+1
    return {"title":text(doc.one('title')), "canonical":urljoin(url,attr(doc.one('link[rel="canonical"]'),'href') or url),
            "language":attr(doc.one('html'),'lang'), "metas":metas,
            "links":[{**l,'rel':attr(n,'rel'),'region':region(n)} for n,l in zip(doc.all('a[href]'),links(doc,url))],
            "headings":[{'level':int(n.tag[1]),'text':text(n),'selector':selector(n),'region':region(n)} for n in doc.all('h1,h2,h3,h4,h5,h6')],
            "sections":[{'selector':selector(n),'heading':text(n.one('h1,h2,h3')),'text':text(n)} for n in sections],
            "tables":tables, "faqs":[{'question':text(n.one('.faqli-title,.faq-question,summary,[itemprop="name"],h3,button')), 'answer':text(n.one('.faqli-content,.faq-answer,[itemprop="acceptedAnswer"],.accordion-body'))} for n in doc.all('.faql-item,.faqli,.faq-item,details,[itemtype*="Question"]') if text(n.one('.faqli-title,.faq-question,summary,[itemprop="name"],h3,button'))],
            "forms":forms,"images":[{'url':urljoin(url,attr(n,'data-src') or attr(n,'src')),'alt':attr(n,'alt'),'srcset':n.attrs.get('srcset'),'width':n.attrs.get('width'),'height':n.attrs.get('height')} for n in doc.all('img')],
            "microdata":[{'type':attr(n,'itemtype'),'id':attr(n,'itemid'),'properties':[{'name':attr(c,'itemprop'),'value':attr(c,'content') or attr(c,'href') or text(c)} for c in n.all('[itemprop]')]} for n in doc.all('[itemscope]')],
            "tourPackages":packages,"jsonld":jsonld,"endpointRefs":[{'name':m[0],'path':m[1]} for n in doc.all('script') if not attr(n,'src') for m in re.findall(r'''(\w+)\s*:\s*_defines\.domain\s*\+\s*['"]([^'"]+)['"]''',text(n))],
            "scripts":[urljoin(url,attr(n,'src')) for n in doc.all('script[src]')],
            "domStats":stats,
            "contentText":text(doc.one('body') or doc) if not doc.one('body') else doc.one('body').text(skip=('script','style','noscript','header','footer','nav','.modal','[id*="Auth"]','[id*="auth"]')),
            "html":doc.serialize(sanitize=True)}


def entities(body, url, jsonld):
    doc = Document(body).root
    tour = doc.one('#tourCaptureRoot,.tours-item-page')
    result = None
    if tour:
        cards = tour.all('.hotelPrice .card[data-hotel-name]')
        card_ordinals = {id(card):i for i,card in enumerate(cards)}
        sections = tour.all('#tourHotels')
        package_hotels = sections[0].all('.pi-content') if len(sections) == 1 else []
        boxes, price_nodes = tour.all('.pricesBoxes'), tour.all('.priceItem')
        fixed_package = (attr(tour, 'id') == 'tourCaptureRoot' and not cards and
            len(sections) == 1 and text(sections[0].one('h2')).replace('\u200c', ' ') == 'هتل های محل اقامت' and
            package_hotels and all(text(h.one('.pich-title')) and not re.search(r'\b(?:یا|OR)\b', text(h.one('.pich-title')), re.I) for h in package_hotels) and
            len(boxes) == 1 and price_nodes and all(n.closest('.pricesBoxes') is boxes[0] for n in price_nodes))
        def hotel_record(n):
            attrs = {re.sub(r'-([a-z])',lambda m:m[1].upper(),k[5:]):v for k,v in n.attrs.items() if k.startswith('data-')}
            if fixed_package and n in package_hotels:
                attrs.update(priceGroupOrdinal=0, priceGroupScope='fixed_package',
                             priceGroupExpectedCount=len(package_hotels), priceGroupMemberCount=1)
            if id(n) in card_ordinals:
                attrs['priceGroupOrdinal'] = card_ordinals[id(n)]
                headings = n.all('.rightM h6')
                attrs['priceGroupMemberCount'] = len(headings) or 1
                if len(headings)>1:
                    members = []
                    for heading in headings:
                        row = heading.closest('.row')
                        if row is None or len(row.all('h6')) != 1:
                            members = []; break
                        stars = re.search(r'([۰-۹٠-٩\d]+)\s*ستاره',text(row.one('.starHotelTheme2')))
                        members.append({'name':text(heading),'description':row.text(skip=('.prices',)),
                            'attributes':{'city':text(row.one('.city')),'stars':stars[1] if stars else None,
                                          'roomService':text(row.one('.badge'))},
                            'links':links(row,url), 'images':[{'url':urljoin(url,attr(im,'data-src') or attr(im,'src')),'alt':attr(im,'alt')} for im in row.all('img')]})
                    if members: attrs['priceGroupMembers'] = members
            return {'name':text(n.one('.pich-title,h6')) or attr(n,'data-hotel-name'),'description':text(n),
                    'links':links(n,url),'attributes':attrs,
                    'images':[{'url':urljoin(url,attr(im,'data-src') or attr(im,'src')),'alt':attr(im,'alt')} for im in n.all('img')]}
        prices = []
        for n in tour.all('.priceItem'):
            parts = [{'amount_text':text(c.one('span')), 'text':text(c), **unit(c)} for c in n.all('.priceItemDollar,.priceItemToman')]
            hotel = n.closest('.card[data-hotel-name]')
            if not parts and n.one('.price'):
                parts = [{'amount_text':text(n.one('.price')), 'text':text(n.one('.price')), 'hotel_name':attr(hotel,'data-hotel-name') or None, **unit(n)}]
            if hotel is not None and id(hotel) in card_ordinals:
                for part in parts:
                    part.update(hotel_name=attr(hotel,'data-hotel-name'),hotel_group_ordinal=card_ordinals[id(hotel)])
            elif fixed_package:
                for part in parts:
                    part.update(hotel_group_ordinal=0, hotel_group_scope='fixed_package')
            prices.append({'label':text(n.one('.priceItemTop,small')),'text':text(n),'components':parts})
        result = {'title':text(tour.one('h1')),'itinerary':text(tour.one('.tourHeader h2')),
            'info':[{'label':text(n.one('.tourInfoSub')),'value':text(n.one('.tourInfoTitle'))} for n in tour.all('.tourInfoCon')],
            'inclusions':[text(n) for n in tour.all('.tourServiceTitle')], 'conditions':text(tour.one('.tourPackageDesc')),
            'pdf_links':[l for l in links(tour,url) if 'pdf' in l['url'] or 'دانلود' in l['text']], 'prices':prices,
            'hotels':[hotel_record(n) for n in tour.all('#tourHotels .pi-content,.hotelPrice .card[data-hotel-name]')],
            'segments':[{'id':attr(n,'id'),'label':text(doc.one('#'+attr(n,'aria-labelledby'))) if attr(n,'aria-labelledby') else '',
                         'text':text(n),'airlines':[{'name':attr(im,'alt'),'url':urljoin(url,attr(im,'src'))} for im in n.all('img')]}
                        for n in tour.all('.tourFlightDetailsContent .tab-pane')],
            'program':[{'title':text(n.one('.pich-title')),'description':n.text(skip=('.pich-title',))} for n in tour.all('#tourPlans .pi-content')]}
    nodes = []
    def scan(value):
        if isinstance(value,list):
            for item in value: scan(item)
        elif isinstance(value,dict):
            nodes.append(value)
            if '@graph' in value: scan(value['@graph'])
    scan(jsonld)
    schema = next((n for n in nodes if any(t in {'Article','BlogPosting','NewsArticle'} for t in (n.get('@type') if isinstance(n.get('@type'),list) else [n.get('@type')]))),next((n for n in nodes if n.get('@type')=='WebPage'),{}))
    wp = re.search(r'/wp/v2/(posts|pages)/(\d+)',attr(doc.one('link[rel="alternate"][type="application/json"]'),'href'))
    body_class = attr(doc.one('body'),'class')
    post = 'single-post' in body_class.split()
    page = bool(re.search(r'\bpage-id-\d+\b',body_class))
    entry = doc.one('#post,.entry-content,.post-content,.elementor-widget-theme-post-content') or (doc.one('.asys-main,.t-content') if wp else None)
    article = None
    if (post or page or wp) and entry:
        ident = re.search(r'\b(?:postid|page-id)-(\d+)',body_class)
        article = {'wordpress_id':int(wp[2] if wp else ident[1]) if wp or ident else None,
            'title':schema.get('headline') or text(doc.one('h1')) or schema.get('name'), 'author':schema.get('author'),
            'published_at':schema.get('datePublished') or attr(doc.one('meta[property="article:published_time"]'),'content') or None,
            'modified_at':schema.get('dateModified') or attr(doc.one('meta[property="article:modified_time"]'),'content') or None,
            'body_text':text(entry),'body_html':''.join(html.escape(c) if isinstance(c,str) else c.serialize(sanitize=True) for c in entry.children),
            'metadata':{**schema,'_wordpress_type':wp[1] if wp else 'posts' if post else 'pages','_body_selector':'#'+entry.attrs['id'] if attr(entry,'id') else attr(entry,'class')}}
    contacts = [{'kind':'phone' if n.attrs['href'].startswith('tel:') else 'email','value':re.sub(r'^(?:tel|mailto):','',n.attrs['href']).split('?')[0],'label':text(n)} for n in doc.all('a[href^="tel:"],a[href^="mailto:"]')]
    return {'tour':result,'article':article,'contacts':contacts}

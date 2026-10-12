"""Deterministic, bounded public source groups; never retain account/form input data."""
import hashlib
import re
from urllib.parse import urlsplit, parse_qs
from travel_crawlers.core.html import Document, Node
from .scope import public_link

VERSION = 'dalahoo-dom-3'
MAX_TEXT = 16000

def text(n):
    return n.text(skip=('script','style','noscript')) if n else ''

def children(n, tags=None):
    return [c for c in n.children if isinstance(c,Node) and (not tags or c.tag in tags)] if n else []

def _clean_line(value):
    return re.sub(r'\s+', ' ', value).strip()

def _paragraph_lines(node):
    """Split only the observed icon + decorative '=' boundary, not prose equals."""
    def tokens(parent):
        for child in parent.children:
            if isinstance(child, str):
                yield ('text', child)
            elif child.tag == 'br':
                yield ('break', '')
            elif child.tag == 'i' and not text(child):
                yield ('icon', '')
            else:
                yield from tokens(child)

    parts = list(tokens(node))
    separators = set()
    for i, (kind, _) in enumerate(parts):
        if kind != 'icon':
            continue
        j = i + 1
        while j < len(parts) and parts[j][0] == 'text' and not parts[j][1].strip():
            j += 1
        if j < len(parts) and parts[j][0] == 'text' and re.match(r'^\s*=\s*\S', parts[j][1]):
            separators.add(j)
    lines, pending = [], ''
    for i, (kind, value) in enumerate(parts):
        if kind == 'break' or i in separators:
            if line := _clean_line(pending):
                lines.append(line)
            pending = ''
        if kind == 'text':
            pending += re.sub(r'^\s*=\s*', '', value, count=1) if i in separators else value
    if line := _clean_line(pending):
        lines.append(line)
    return lines

def _dish_lines(node):
    lines, pending = [], ''
    def flush():
        nonlocal pending
        if line := _clean_line(pending):
            lines.append(line)
        pending = ''
    for child in node.children:
        if isinstance(child, str):
            pending += child
            continue
        flush()
        if child.tag == 'br':
            continue
        if 'comma' in child.attrs.get('class', '').split():
            for item in child.children:
                value = _clean_line(item if isinstance(item, str) else text(item))
                if value:
                    lines.append(value)
        elif child.tag == 'p':
            lines.extend(_paragraph_lines(child))
        elif line := text(child):
            lines.append(line)
    flush()
    if not lines and (line := text(node)):
        lines = [line]
    # The original part.text is capped at MAX_TEXT; cap additional display data too.
    remaining, bounded = MAX_TEXT, []
    for line in lines:
        if remaining <= 0:
            break
        bounded.append(line[:remaining])
        remaining -= len(bounded[-1])
    return bounded

def trip_id(url):
    p=urlsplit(url)
    values=parse_qs(p.query).get('id',[])
    return values[0] if p.path=='/trip.cfm' and len(values)==1 and re.fullmatch(r'\d{1,9}',values[0]) else None

def listing(html, url):
    root=Document(html).root
    cards=[]
    for ordinal,n in enumerate(root.all('#moreInfo .trippack')):
        links=[link for a in n.all('a[href]') if (link:=public_link(a.attrs['href'],url)) and trip_id(link)]
        ids={trip_id(link) for link in links}
        if len(ids)!=1:
            raise ValueError('listing_card_identity_drift')
        cards.append({'id':ids.pop(),'url':links[0], 'text':text(n)[:2000], 'selector':f'#moreInfo .trippack[{ordinal}]'})
        if len(cards)>500:
            raise ValueError('listing_candidate_limit')
    empty='در حال حاضر توری برای اجرا وجود ندارد.' in text(root)
    if not cards and not empty:
        raise ValueError('listing_markup_drift')
    return cards

def detail(html, url):
    root=Document(html).root
    tour=root.one('article.tour')
    primary=tour.one('.tripline') if tour else None
    if not tour or not primary or not primary.one('h1'):
        raise ValueError('detail_markup_drift')
    identity=re.search(r'کد:\s*(\d+)',text(primary))
    if not identity or identity[1]!=trip_id(url):
        raise ValueError('detail_source_identity_drift')
    for node in list(tour.walk()):
        if re.search(r'comment|review|testimonial|matlab_comm|matcom_',node.attrs.get('id','')+' '+node.attrs.get('class',''),re.I):
            if node.parent and node in node.parent.children:node.parent.children.remove(node)
    glance=[]
    for n in tour.all('.inaglance .right .row')[:40]:
        cells=children(n,{'div'})
        if len(cells)==3:
            glance.append({'label':text(cells[1]),'value':text(cells[2])[:4000], 'selector':'.inaglance .right .row'})
    program=[]
    for i,n in enumerate(tour.all('.itinerary .eachday')[:60]):
        parts=[{'text':text(c)[:MAX_TEXT], 'display_lines':_dish_lines(c),
                'selector':f'.itinerary .eachday[{i}] .dish[{j}]'} for j,c in enumerate(n.all('.dish')[:20])]
        program.append({'day':text(n.one('.circleon i')), 'date':text(n.one('.whichDay')),
                        'text':'\n'.join(p['text'] for p in parts),'parts':parts,'selector':f'.itinerary .eachday[{i}]'})
    group=tour.one('#tb_hotel')
    hotels,rates=[],[]
    complete=False
    if group:
        rows=group.all('.tb_second table tr')
        for i,row in enumerate(rows[1:]):
            cells=children(row,{'td','th'})
            if len(cells)!=3:
                continue
            hotels.append({'name':text(cells[0]),'city':text(cells[1]),'nights':text(cells[2]),
                'stars':len(cells[0].all('.fa-star')) or None, 'ordinal':i,'group':'tb_hotel','selector':f'#tb_hotel .tb_second tr[{i+1}]'})
        complete=bool(rows and len(hotels)==len(rows)-1 and all(h['name'] and h['city'] and re.fullmatch(r'\d+',h['nights']) for h in hotels))
        for i,n in enumerate(children(group.one('.tb_first'),{'div'})):
            cells=children(n,{'div'})
            if len(cells)==2:
                rates.append({'label':text(cells[0]),'value':text(cells[1]),'group':'tb_hotel','selector':f'#tb_hotel .tb_first div[{i}]'})
    form=tour.one('#information_form');select=form.one('#p_select') if form else None
    action=public_link(form.attrs.get('action',''),url,booking=True) if form else None
    choices=[o.attrs.get('value') for o in select.all('option') if o.attrs.get('value') in {'1','3'} and 'disabled' not in o.attrs] if select else []
    enabled=bool(action and trip_id(action.replace('/trip_order.cfm','/trip.cfm'))==trip_id(url)
        and select and 'disabled' not in select.attrs and choices and any('disabled' not in n.attrs for n in form.all('input[type="submit"],button[type="submit"]')))
    # Capture explicit per-person display only; no hidden prices or personal fields.
    per_person=text(form.one('#cspan_show')) if form else ''
    sections=[]
    for selector in ['.attraction','.tableres2','.some','.needed']:
        for i,n in enumerate(tour.all(selector)[:10]):
            value=text(n)
            if any(t in value for t in ('شماره شبا','شماره کارت','شماره حساب')):
                continue
            sections.append({'selector':f'{selector}[{i}]','text':value[:MAX_TEXT]})
    return {'version':VERSION,'source_url':url,'source_id':trip_id(url),'title':text(primary.one('h1')),
            'primary':text(primary)[:4000], 'glance':glance,'program':program,
            'hotel_group':{'id':'tb_hotel','complete':complete,'expected':len(group.all('.tb_second table tr'))-1 if group else 0,'members':hotels,'rates':rates,'additional_fare':text(group.one('#tb_desc')) if group else ''},
            'booking':{'action':action,'enabled':enabled,'choices':choices,'per_person':per_person},
            'sections':sections, 'source_sha256':hashlib.sha256(html.encode()).hexdigest()}

def public_fixture_html(html,url):
    """Minimal reproducible source markup; excludes inputs, scripts and private regions."""
    import html as escape
    from .scope import sanitize_groups
    root=Document(html).root
    tour=root.one('article.tour')
    def safe(node):
        identity=node.attrs.get('id','')+' '+node.attrs.get('class','')
        if node.tag in {'script','style','iframe','img','input','textarea','form','select','button'} or re.search(r'comment|review|testimonial|matcom|matlab_comm',identity,re.I):
            return ''
        attrs={k:v for k,v in node.attrs.items() if k in {'id','class','rowspan','colspan','dir'}}
        if node.tag=='a' and (link:=public_link(node.attrs.get('href',''),url)):attrs['href']=link
        attrtext=''.join(' '+k+'="'+escape.escape(v,quote=True)+'"' for k,v in attrs.items())
        value=''.join(escape.escape(c) if isinstance(c,str) else safe(c) for c in node.children)
        return '<'+node.tag+attrtext+'>'+value+'</'+node.tag+'>'
    if not tour:
        return '<div id="moreInfo">'+''.join(safe(n) for n in root.all('#moreInfo .trippack'))+'</div>'
    selected=tour.all('.tripline,.inaglance,.itinerary,#tb_hotel,.tableres2,.attraction,.some,.needed')
    selected=[n for n in selected if not any(t in text(n) for t in ('شماره شبا','شماره حساب','شماره کارت'))]
    result='<article class="tour">'+''.join(safe(n) for n in selected)
    form=tour.one('#information_form')
    if form:
        action=public_link(form.attrs.get('action',''),url,booking=True)
        select=form.one('#p_select')
        options=sanitize_groups({'controls':[{'id':'p_select','options':[{'text':text(o),'value':o.attrs.get('value','')} for o in select.all('option')]}]},url)['controls'][0]['options'] if select else []
        result+='<form id="information_form" action="'+escape.escape(action or '',quote=True)+'"><select id="p_select"'+(' disabled' if select is None or 'disabled' in select.attrs else '')+'>'
        for option in options:
            original=next((o for o in select.all('option') if o.attrs.get('value')==option['value']),None)
            result+='<option value="'+option['value']+'"'+(' disabled' if original and 'disabled' in original.attrs else '')+'>'+escape.escape(option['text'])+'</option>'
        result+='</select>'
        price=form.one('#cspan_show')
        if price:result+='<span id="cspan_show">'+escape.escape(text(price))+'</span>'
        enabled=any('disabled' not in n.attrs for n in form.all('input[type="submit"],button[type="submit"]'))
        result+='<button type="submit"'+(' disabled' if not enabled else '')+'>ثبت</button></form>'
    return result+'</article>'

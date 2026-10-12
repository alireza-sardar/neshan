"""Observed Hipersia HTML templates; no scripts, forms or unrelated services."""

import re
import hashlib
from html import escape
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit

from travel_crawlers.core.serialization import safe_url
from travel_crawlers.normalization import DIGITS

from .config import ORIGIN
from .relationships import capture, selector

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
BLOCK = {"section", "div", "p", "li", "h1", "h2", "h3", "h4", "h5", "tr", "ul", "ol", "table", "article"}
DROP = {"script", "style", "form", "input", "button", "iframe", "noscript", "svg"}
PARSER_VERSION = "hipersia-html-v3"
MAX_NODES = 25000
MAX_DEPTH = 100
MAX_CHARACTERS = 2 * 1024 * 1024


def clean(value):
    return re.sub(r"\s+", " ", value).strip()


def scoped_url(url, *, detail=False):
    p = urlsplit(urljoin(ORIGIN, url))
    if (p.scheme != "https" or p.hostname not in ("www.hipersia.com", "hipersia.com")
            or p.username or p.password or p.port or p.fragment):
        raise ValueError("URL is outside the Hipersia public tour scope")
    if detail:
        m = re.fullmatch(r"/service/(\d+)(?:/[^?#]*)?", p.path)
        if not m or p.query:
            raise ValueError("Expected a Hipersia tour detail URL")
        return f"{ORIGIN}/service/{m[1]}"
    pairs = parse_qsl(p.query, keep_blank_values=True)
    q = dict(pairs)
    if (p.path != "/servicelist" or len(pairs) != len(q) or q.get("menuId") not in ("5", "7")
            or set(q) - {"menuId", "page", "submit"} or ("page" in q and not re.fullmatch(r"[1-9]\d{0,2}", q["page"]))):
        raise ValueError("Expected a native Hipersia tour list")
    return ORIGIN + p.path + "?" + urlencode(sorted((k, v) for k, v in q.items() if k != "submit"))


class Node:
    def __init__(self, tag="root", attrs=(), parent=None):
        self.tag, self.attrs, self.parent, self.children = tag, dict(attrs), parent, []

    def walk(self, tag=None):
        for child in self.children:
            if isinstance(child, Node):
                if tag is None or child.tag == tag:
                    yield child
                yield from child.walk(tag)

    def has(self, cls):
        return cls in self.attrs.get("class", "").split()

    def text(self, *, lines=False):
        parts = []
        for c in self.children:
            if isinstance(c, str):
                parts.append(c)
            else:
                if c.tag in DROP or c.tag == "del" or c.attrs.get("id") == "pointsDetails":
                    continue
                s = c.text(lines=lines)
                if lines and (c.tag in BLOCK or c.tag == "br"):
                    parts.extend(["\n", s, "\n"])
                else:
                    parts.append(s)
        value = "".join(parts)
        return "\n".join(clean(s) for s in value.splitlines() if clean(s)) if lines else clean(value)

    def html(self):
        # Preserve only public semantic attributes, never browser identity/data-*.
        if self.tag in DROP or self.attrs.get("id") == "pointsDetails":
            return ""
        if self.tag == "table" and any(x in self.text() for x in ("شماره حساب", "شماره کارت", "شماره شبا")):
            return ""
        attrs = []
        for k in ("id", "class", "href", "src", "alt", "title", "rowspan", "colspan", "scope", "headers", "aria-labelledby", "aria-controls"):
            if k in self.attrs:
                value = self.attrs[k]
                if k in ("href", "src"):
                    value = value if k == "href" and re.fullmatch(r"#[A-Za-z][\w:.-]*", value) else safe_url(value)
                if k in ("href", "src") and urlsplit(value).scheme not in ("", "https", "http"):
                    continue
                attrs.append(f' {k}="{escape(value, quote=True)}"')
        body = "".join(c.html() if isinstance(c, Node) else escape(c) for c in self.children)
        if self.tag == "root":
            return body
        return f"<{self.tag}{''.join(attrs)}>" + ("" if self.tag in VOID else body + f"</{self.tag}>")


class Tree(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        if len(html) > MAX_CHARACTERS:
            raise ValueError("Hipersia decoded HTML character cap exceeded")
        self.root = Node()
        self.stack = [self.root]
        self.nodes = 0
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.nodes += 1
        if self.nodes > MAX_NODES or len(self.stack) >= MAX_DEPTH:
            raise ValueError("Hipersia HTML node/depth cap exceeded")
        n = Node(tag, attrs, self.stack[-1])
        self.stack[-1].children.append(n)
        if tag not in VOID:
            self.stack.append(n)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def first(root, tag):
    return next(root.walk(tag), None)


def parse_listing(html, url):
    url = scoped_url(url)
    tree = Tree(html).root
    heading = first(tree, "h1")
    menu = dict(parse_qsl(urlsplit(url).query))["menuId"]
    expected = {"5": "تور خارجی", "7": "تور ورودی"}[menu]
    if not heading or heading.text() != expected:
        raise ValueError("Unrecognized Hipersia tour-list heading")
    cards, snapshots, card_groups = {}, [heading.html()], []
    for article in tree.walk("article"):
        if not article.has("col-12") or not article.has("h-100"):
            continue
        h = first(article, "h2")
        a = first(h, "a") if h else None
        if not a or not a.text().startswith("تور"):
            raise ValueError("Unrecognized Hipersia candidate tour card")
        target = scoped_url(a.attrs.get("href", ""), detail=True)
        sid = target.rsplit("/", 1)[1]
        subtitle = first(article, "h3")
        sections = list(article.walk("section"))
        duration = next((n.text() for n in sections if n.has("fontSize1") and n.tag == "section"), "")
        price = next((n.text() for n in sections if n.has("mt-3") and n.parent and n.parent.has("p-2")), "")
        card = {"service_id": sid, "url": target, "title": a.text(),
                      "subtitle": subtitle.text() if subtitle else "", "duration": duration, "price": price,
                      "source_group": {"source_url": url, "key": f"card:{len(card_groups)}", "parent_key": "native_list",
                          "published_id": article.attrs.get("id"), "service_id": sid,
                          "ordinal": len(card_groups), "selector": selector(article)}}
        card_groups.append(card)
        cards[sid] = card
        snapshots.append(article.html())
    total_match = re.search(r"(\d+)\s*رکورد یافت شد", tree.text().translate(DIGITS))
    total = int(total_match[1]) if total_match else None
    if total is None or (total > 0 and not cards):
        raise ValueError("Missing Hipersia inventory evidence")
    if total == 0 and (cards or not any(n.attrs.get("id") == "hipersiaListing" or
            (n.tag == "section" and n.has("col-lg-9") and n.has("overflow-hidden")) for n in tree.walk())):
        raise ValueError("Ambiguous Hipersia empty inventory")
    if total is not None:
        snapshots.insert(1, f"<section>{total} رکورد یافت شد.</section>")
    next_urls = []
    unknown_paging = False
    for a in tree.walk("a"):
        p = urlsplit(urljoin(ORIGIN, a.attrs.get("href", "")))
        if "page" not in dict(parse_qsl(p.query)):
            continue
        try:
            target = scoped_url(a.attrs.get("href", ""))
            if dict(parse_qsl(urlsplit(target).query)).get("menuId") == menu and target != url:
                next_urls.append(target)
                snapshots.append(f'<a href="{escape(target, quote=True)}">page</a>')
        except ValueError:
            unknown_paging = True
    return {"title": heading.text(), "total": total, "cards": list(cards.values()), "card_groups": card_groups,
            "root_group": {"key": "native_list", "source_url": url, "title": heading.text()},
            "pages": sorted(set(next_urls)), "unknown_paging": unknown_paging}, '<section id="hipersiaListing">' + "\n".join(snapshots) + '</section>'


def parse_detail(html, service_id, *, sanitized=False):
    tree = Tree(html).root
    root = next((n for n in tree.walk() if n.attrs.get("id") == "serviceContent"), None)
    if root is None:
        raise ValueError("Missing Hipersia serviceContent")
    # Reparse the sanitized public fragment so irrelevant sensitive text cannot leak to facts.
    snapshot = html if sanitized else root.html()
    if not sanitized:
        root = Tree(snapshot).root
    title = first(root, "h1")
    if not title or not title.text().startswith("تور"):
        raise ValueError("Unrecognized Hipersia tour identity")
    text = root.text(lines=True)
    code = re.search(r"کد سرویس:\s*(\d+)", text.translate(DIGITS))
    if not code or code[1] != str(service_id):
        raise ValueError("Hipersia detail service identity mismatch")
    relationships, prices = capture(root)
    relationships["root_group"] = {"key": "service", "published_id": "serviceContent",
                                   "source_service_id": str(service_id), "selector": "#serviceContent"}
    relationships["scope"] = {"source_url": f"{ORIGIN}/service/{service_id}",
                              "public_html_sha256": hashlib.sha256(snapshot.encode()).hexdigest(),
                              "parser_version": PARSER_VERSION}
    sections = []
    for n in root.walk("section"):
        if n.has("mt-5") and any(isinstance(c, Node) and c.tag in ("p", "ul", "ol") for c in n.children):
            sections.append(n.text(lines=True))
    # h1's column provides subtitle, description and summary without the price/sidebar.
    summary = title.parent.text(lines=True)
    duration = next((line for line in text.splitlines() if re.fullmatch(r"\d+\s*روز(?:ه|\s*و\s*\d+\s*شب)?", line.translate(DIGITS))), "")
    return {"service_id": str(service_id), "title": title.text(), "text": text, "duration": duration,
            "summary_text": summary, "sections": sections, "prices": prices,
            "relationships": relationships}, snapshot

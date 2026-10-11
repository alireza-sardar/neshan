"""Tahagasht URL scope, page types and API classification rules."""

import re
from urllib.parse import (
    parse_qsl,
    quote,
    unquote,
    urlencode,
    urljoin,
    urlsplit,
    urlunsplit,
)

from .config import ORIGIN

PRIVATE = re.compile(
    r"^/(?:auth|profile|api|web_api)(?:/|$)|/weblog/(?:wp-json|wp-admin|wp-content|wp-includes|wp-login|xmlrpc)|reservation|callback|payment|logout", re.IGNORECASE
)
FILE = re.compile(r"\.(?:jpg|jpeg|png|gif|webp|svg|css|js|woff2?|ttf|zip|mp4|pdf)$", re.IGNORECASE)
QUERY_KEYS = {"page", "p", "paged", "cpage", "page_number", "category", "cat"}

def normalize_url(url, base=ORIGIN):
    try:
        p = urlsplit(urljoin(base, url.strip()))
        if p.scheme not in ("http", "https") or p.hostname not in (
            "www.tahagasht.com", "tahagasht.com"
        ) or p.username or p.password or p.port not in (None, 80, 443):
            return None
        path = unquote(p.path or "/").rstrip("/") or "/"
        if PRIVATE.search(path) or FILE.search(path) or path == "/index.php":
            return None
        query = sorted((k, v) for k, v in parse_qsl(p.query) if k in QUERY_KEYS)
        return urlunsplit(("https", "www.tahagasht.com", quote(path, safe="/!$&'()*+,;=:@-._~"), urlencode(query), ""))
    except (TypeError, ValueError):
        return None


def page_type(url):
    parts = unquote(urlsplit(url).path).strip("/").split("/")
    return {"": "home", "tours": "tour", "visas": "visa", "flight": "flight",
            "flights": "flight", "hotel": "hotel", "hotels": "hotel",
            "blog": "blog", "weblog": "blog", "page": "content"}.get(parts[0], parts[0])

def endpoint_class(name, path):
    text = name + " " + path
    if re.search(r"auth|profile|user/|users/|offline|ticket/|contract|support/", text, re.IGNORECASE):
        return "account_or_private"
    if re.search(r"book|reserv|pay|coupon|newsletter|contact|form|let[._]me|add|remove|edit", text, re.IGNORECASE):
        return "mutation_or_form"
    return "public_lookup_or_search"

def wire_url(url):
    p = urlsplit(url)
    if (p.path == "/weblog" or p.path.startswith("/weblog/")) and "/wp-" not in p.path and not re.search(r"\.(xml|php|txt|json)$", p.path):
        return urlunsplit((p.scheme,p.netloc,p.path.rstrip("/")+"/",p.query,""))
    return url

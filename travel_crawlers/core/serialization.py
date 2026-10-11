"""Sanitize and serialize public archive evidence across agency crawlers."""

import gzip
import json
import os
import re
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

SECRET = re.compile(r"password|token|authorization|cookie|session|otp|csrf|secret|nonce|api[-_]?key", re.IGNORECASE)

def utc():
    return datetime.now(timezone.utc).isoformat()


def jsdump(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def redact(value):
    if isinstance(value, dict):
        return {k: "<redacted>" if SECRET.search(k) else redact(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, str):
        return re.sub(r"((?:data-)?(?:nonce|csrf|token|session|password|api[-_]?key)\s*=\s*)([\"'])(.*?)\2", lambda m: m[1] + m[2] + "<redacted>" + m[2], value, flags=re.IGNORECASE)
    return value


def safe_url(url):
    p = urlsplit(url)
    query = [(k, "<redacted>" if SECRET.search(k) else v) for k, v in parse_qsl(p.query)]
    return urlunsplit((p.scheme, p.netloc, p.path, urlencode(query), ""))

def write_private(path, value, compressed=False):
    payload = value.encode() if isinstance(value, str) else jsdump(value).encode()
    path.write_bytes(gzip.compress(payload) if compressed else payload)
    os.chmod(path, 0o600)


def json_body(body):
    if not body:
        return None
    try:
        return redact(json.loads(body))
    except (ValueError, TypeError):
        if "=" in body and "<" not in body:
            return redact(dict(parse_qsl(body)))
        return {"unparsed_length": len(body)}



"""Configuration for attaching to the operator's existing Chrome browser."""

import ipaddress
from urllib.parse import urlsplit

DEFAULT_CDP_URL = "http://127.0.0.1:9339"


def validate_cdp_url(value: str) -> str:
    parsed = urlsplit(value)
    try:
        host = parsed.hostname
        port = parsed.port
        loopback = host == "localhost" or (
            host is not None and ipaddress.ip_address(host).is_loopback
        )
    except ValueError:
        loopback = False
        port = None
    if (
        parsed.scheme != "http"
        or not loopback
        or port is None
        or parsed.username
        or parsed.password
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("CDP URL must be a loopback HTTP endpoint with an explicit port")
    return value.rstrip("/")

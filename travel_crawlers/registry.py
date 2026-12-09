"""Explicit registry; add each new agency's lightweight adapter here.

Importing a registration must never connect to Chrome or open a database.
"""

from travel_crawlers.agencies.tahagasht.adapter import AGENCY as TAHAGASHT
from travel_crawlers.agencies.dalahoo.adapter import AGENCY as DALAHOO
from travel_crawlers.agencies.arand.adapter import AGENCY as ARAND
from travel_crawlers.agencies.narvan.adapter import AGENCY as NARVAN
from travel_crawlers.agencies.alibaba.adapter import AGENCY as ALIBABA
from travel_crawlers.agencies.eligasht.adapter import AGENCY as ELIGASHT
from travel_crawlers.models import AgencySpec

AGENCIES = {TAHAGASHT.slug: TAHAGASHT, DALAHOO.slug: DALAHOO, ARAND.slug: ARAND,
            NARVAN.slug: NARVAN, ALIBABA.slug: ALIBABA, ELIGASHT.slug: ELIGASHT}


def get_agency(slug: str) -> AgencySpec:
    try:
        return AGENCIES[slug]
    except KeyError:
        raise ValueError(f"Unknown agency {slug!r}; available: {', '.join(sorted(AGENCIES))}") from None


def tours_agencies() -> tuple[AgencySpec, ...]:
    """Enabled Tours providers, resolved lazily without importing search adapters."""
    specs = (spec for spec in AGENCIES.values() if spec.tours_enabled)
    return tuple(sorted(specs, key=lambda spec: (spec.display_order, spec.slug)))


def tours_agency(slug: str) -> AgencySpec:
    spec = get_agency(slug)
    if not spec.tours_enabled:
        raise ValueError(f"Agency {slug!r} is not enabled for Tours")
    return spec


def create_crawler(slug, **options):
    """Instantiate an agency only if it implements the shared abstract contract."""
    from importlib import import_module

    from travel_crawlers.base import BaseTravelCrawler

    spec = get_agency(slug)
    if not spec.crawler_factory:
        raise ValueError(f"{slug} has no shared crawler implementation")
    module, name = spec.crawler_factory.split(":", 1)
    factory = getattr(import_module(module), name)
    if not isinstance(factory, type) or not issubclass(factory, BaseTravelCrawler):
        raise TypeError("Registered crawler must inherit BaseTravelCrawler")
    crawler = factory(**options)
    if crawler.agency.id != slug:
        raise ValueError("Crawler factory agency identity does not match registration")
    return crawler

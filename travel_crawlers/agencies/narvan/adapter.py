"""Lazy Narvan registration; explicitly enabled after source qualification."""
import os
from travel_crawlers.models import AgencySpec,CommandSpec

AGENCY=AgencySpec(slug='narvan',name='Narvan Ecotour / نارون اکوتور',name_fa='نارون اکوتور',
    origin='https://narvanecotour.com/',
    crawler_factory='travel_crawlers.agencies.narvan.provider:NarvanCrawler',
    tours_enabled=os.getenv('NARVAN_TOURS_ENABLED') == '1',
    search_adapter='travel_crawlers.agencies.narvan.search_facts',display_order=4,
    commands={name:CommandSpec(description,'travel_crawlers.agencies.narvan.cli:main',(name,)) for name,description in {
        'crawl':'Refresh Narvan primary listings and sitemap; normalize bounded details',
        'normalize':'Normalize archived public observations without network collection',
        'discover':'Refresh primary listings and declared sitemap graph only',
        'status':'Read source archive status without collection',
    }.items()})

"""Lightweight Arand registration; no collection on import."""
import os
from travel_crawlers.models import AgencySpec, CommandSpec

AGENCY=AgencySpec(slug='arand',name='Arand Tour / آرند تور',name_fa='آرند تور',
    origin='https://arandtour.com/',
    crawler_factory='travel_crawlers.agencies.arand.provider:ArandCrawler',
    tours_enabled=(os.getenv('ARAND_TOURS_PREVIEW') == '1' or
                   os.getenv('ARAND_TOURS_ENABLED') == '1'),
    search_adapter='travel_crawlers.agencies.arand.search_facts',display_order=3,
    commands={name:CommandSpec(description,'travel_crawlers.agencies.arand.cli:main',(name,)) for name,description in {
        'crawl':'Refresh public Arand listings/sitemap and normalize bounded detail candidates',
        'normalize':'Resume normalization from archived public observations',
        'discover':'Refresh primary listings and sitemap without detail collection',
        'status':'Read Arand archive status without collection',
    }.items()})

"""Lightweight Arand registration; no collection on import."""
from travel_crawlers.models import AgencySpec, CommandSpec

AGENCY=AgencySpec(slug='arand',name='Arand Tour / آرند تور',name_fa='آرند تور',
    origin='https://arandtour.com/',
    crawler_factory='travel_crawlers.agencies.arand.provider:ArandCrawler',
    tours_enabled=False,search_adapter=None,display_order=3,
    commands={name:CommandSpec(description,'travel_crawlers.agencies.arand.cli:main',(name,)) for name,description in {
        'crawl':'Refresh public Arand listings/sitemap and normalize bounded detail candidates',
        'normalize':'Resume normalization from archived public observations',
        'discover':'Refresh primary listings and sitemap without detail collection',
        'status':'Read Arand archive status without collection',
    }.items()})

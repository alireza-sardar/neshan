"""Lightweight Dalahoo registration; importing it performs no collection."""
from travel_crawlers.models import AgencySpec, CommandSpec

AGENCY=AgencySpec(slug='dalahoo',name='Dalahoo / دالاهو',origin='https://dalahoo.com/',
    crawler_factory='travel_crawlers.agencies.dalahoo.provider:DalahooCrawler',
    commands={name:CommandSpec(description,'travel_crawlers.agencies.dalahoo.cli:main',(name,)) for name,description in {
        'crawl':'Bounded public HTTP discovery and qualified normalized catalog import',
        'normalize':'Resume deterministic normalization from the separate sanitized archive',
        'status':'Read archive status without collection or state reset',
        'discover':'Refresh primary listings and resumable sitemap inventory without detail collection',
        'qualify':'Resume examination of discovered candidates and persist individually qualified normalized offers',
    }.items()})

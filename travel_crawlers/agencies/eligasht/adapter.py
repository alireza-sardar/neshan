"""Lightweight registration; importing it performs no I/O."""
import os
from travel_crawlers.models import AgencySpec, CommandSpec

AGENCY = AgencySpec(slug='eligasht', name='Eligasht / الی گشت', name_fa='الی گشت',
    origin='https://www.eligasht.com/tours',
    crawler_factory='travel_crawlers.agencies.eligasht.provider:EligashtCrawler',
    tours_enabled=os.getenv('ELIGASHT_TOURS_ENABLED') == '1',
    search_adapter='travel_crawlers.agencies.eligasht.search_facts', display_order=5,
    commands={x: CommandSpec(d, 'travel_crawlers.agencies.eligasht.cli:main', (x,)) for x,d in {
        'crawl':'Collect bounded public Eligasht search windows and normalize available package options',
        'normalize':'Normalize archived Eligasht observations without network I/O',
        'status':'Read Eligasht archive status without collection',
    }.items()})

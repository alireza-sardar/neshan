"""Lazy Alibaba registration; Tours publication is opt-in."""
import os
from travel_crawlers.models import AgencySpec,CommandSpec

AGENCY=AgencySpec(slug='alibaba',name='Alibaba / علی‌بابا',name_fa='علی‌بابا',
    origin='https://www.alibaba.ir/',
    crawler_factory='travel_crawlers.agencies.alibaba.provider:AlibabaCrawler',
    tours_enabled=os.getenv('ALIBABA_TOURS_ENABLED')=='1',
    search_adapter='travel_crawlers.agencies.alibaba.search_facts',display_order=5,
    commands={name:CommandSpec(description,'travel_crawlers.agencies.alibaba.cli:main',(name,)) for name,description in {
        'crawl':'Refresh reviewed Alibaba dated APIs and normalize bounded offers',
        'normalize':'Normalize retained Alibaba observations with zero network requests',
        'discover':'Refresh the bounded source archive without catalog writes',
        'status':'Read the Alibaba archive status without collection',
    }.items()})

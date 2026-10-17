"""Public source identities and reviewed collection seeds."""
from urllib.parse import urlsplit,urlunsplit

ORIGIN='https://www.alibaba.ir'
GROUP_API=ORIGIN+'/api/group-tours'
GROUP_DETAIL=ORIGIN+'/gtour/days-tours/europe/pdp/gti01-russia-nornorthernlight'
PACKAGE_ROUTE=ORIGIN+'/tour/iran-isfahan/iran-kish_island'
CHUNK='https://ws.alibaba.ir/api/v1/tour/available-api/available/plp-chunksearch'
RESULT='https://ws.alibaba.ir/api/v3/tour/available-api/available/plp-result'


def clean_detail(slug):
    value=str(slug or '').strip('/')
    return f'{ORIGIN}/gtour/days-tours/all/pdp/{value}' if value else None


def source_url(value):
    try:
        p=urlsplit(value)
        if p.scheme!='https' or p.hostname!='www.alibaba.ir' or p.username or p.password or p.fragment:return None
        path=p.path.rstrip('/') or '/'
        if path==PACKAGE_ROUTE.removeprefix(ORIGIN) or path.startswith('/gtour/'):
            return urlunsplit(('https','www.alibaba.ir',path,'',''))
    except (TypeError,ValueError):pass
    return None

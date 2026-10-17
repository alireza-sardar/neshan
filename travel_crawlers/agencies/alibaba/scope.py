"""Public source identities and reviewed collection seeds."""
from datetime import timedelta
from urllib.parse import urlsplit,urlunsplit

ORIGIN='https://www.alibaba.ir'
GROUP_API=ORIGIN+'/api/group-tours'
GROUP_DETAIL=ORIGIN+'/gtour/days-tours/europe/pdp/gti01-russia-nornorthernlight'
PACKAGE_SEEDS=(
    ('iran-isfahan','iran-kish_island','اصفهان','کیش'),
    ('iran-tehran','turkey-istanbul','تهران','استانبول'),
    ('iran-tehran','united_arab_emirates-dubai','تهران','دبی'),
)
PACKAGE_ROUTES={ORIGIN+'/tour/'+origin+'/'+destination for origin,destination,_,_ in PACKAGE_SEEDS}
PACKAGE_ROUTE=ORIGIN+'/tour/iran-isfahan/iran-kish_island'
PACKAGE_WINDOW_OFFSETS=(14,28)
PACKAGE_NIGHTS=4
CHUNK='https://ws.alibaba.ir/api/v1/tour/available-api/available/plp-chunksearch'
RESULT='https://ws.alibaba.ir/api/v3/tour/available-api/available/plp-result'


def clean_detail(slug):
    value=str(slug or '').strip('/')
    return f'{ORIGIN}/gtour/days-tours/all/pdp/{value}' if value else None


def package_windows(today):
    return tuple((origin,destination,origin_name,destination_name,
        (today+timedelta(days=offset)).isoformat(),
        (today+timedelta(days=offset+PACKAGE_NIGHTS)).isoformat(),'2')
        for origin,destination,origin_name,destination_name in PACKAGE_SEEDS
        for offset in PACKAGE_WINDOW_OFFSETS)


def source_url(value):
    try:
        p=urlsplit(value)
        if p.scheme!='https' or p.hostname!='www.alibaba.ir' or p.username or p.password or p.fragment:return None
        path=p.path.rstrip('/') or '/'
        if ORIGIN+path in PACKAGE_ROUTES or path.startswith('/gtour/'):
            return urlunsplit(('https','www.alibaba.ir',path,'',''))
    except (TypeError,ValueError):pass
    return None

"""Public source identities and CDP-reviewed exact package routes."""
from datetime import date,timedelta
from urllib.parse import urlsplit,urlunsplit

ORIGIN='https://www.alibaba.ir'
GROUP_API=ORIGIN+'/api/group-tours'
GROUP_DETAIL=ORIGIN+'/gtour/days-tours/europe/pdp/gti01-russia-nornorthernlight'
# Each exact pair was produced by a public sitemap destination page's own
# no-date chunk search on 2026-10-17. The extra Isfahan -> Kish pair is the
# independently qualified domestic route from the original source audit.
PACKAGE_SEEDS=(
    ('iran-tehran','turkey-antaliya','تهران','آنتالیا'),
    ('iran-tehran','turkey-istanbul','تهران','استانبول'),
    ('iran-tehran','iran-isfahan','تهران','اصفهان'),
    ('iran-tehran','iran-kish_island','تهران','کیش'),
    ('iran-tehran','russia-moscow','تهران','مسکو'),
    ('iran-tehran','united_arab_emirates-dubai','تهران','دبی'),
    ('iran-tehran','turkey-marmaris','تهران','مارماریس'),
    ('iran-tehran','singapore-singapore','تهران','سنگاپور'),
    ('iran-tehran','iran-ramsar','تهران','رامسر'),
    ('iran-tehran','georgia-tbilisi','تهران','تفلیس'),
    ('iran-tehran','cyprus-ercan','تهران','نیکوزیا'),
    ('iran-isfahan','iran-kish_island','اصفهان','کیش'),
)
PACKAGE_ROUTES={ORIGIN+'/tour/'+origin+'/'+destination for origin,destination,_,_ in PACKAGE_SEEDS}
PACKAGE_ROUTE=ORIGIN+'/tour/iran-isfahan/iran-kish_island'
TIMETABLE_DAYS=30
PACKAGE_WINDOW_LIMIT=64
PACKAGE_HORIZON_DAYS=31
PACKAGE_DATE_SHARDS=4
CHUNK='https://ws.alibaba.ir/api/v1/tour/available-api/available/plp-chunksearch'
RESULT='https://ws.alibaba.ir/api/v3/tour/available-api/available/plp-result'
TIMETABLE='https://ws.alibaba.ir/api/v1/tour/available-api/available/timetable'
CALENDAR_EVENTS='https://ws.alibaba.ir/api/v1/tour/available-api/available/calender-events'


def clean_detail(slug):
    value=str(slug or '').strip('/')
    return f'{ORIGIN}/gtour/days-tours/all/pdp/{value}' if value else None


def timetable_ranges(today,nights):
    """Three overlapping 11-day source calendars cover today through day 30."""
    return tuple(((today+timedelta(days=offset)).isoformat(),
        (today+timedelta(days=offset+nights)).isoformat()) for offset in (5,15,25))


def package_pair_shard(checkin,nights):
    """Spread date/stay scopes while keeping each pair on one daily shard."""
    return (date.fromisoformat(checkin).toordinal()*31+int(nights))%PACKAGE_DATE_SHARDS


def source_url(value):
    try:
        p=urlsplit(value)
        if p.scheme!='https' or p.hostname!='www.alibaba.ir' or p.username or p.password or p.fragment:return None
        path=p.path.rstrip('/') or '/'
        if ORIGIN+path in PACKAGE_ROUTES or path.startswith('/gtour/'):
            return urlunsplit(('https','www.alibaba.ir',path,'',''))
    except (TypeError,ValueError):pass
    return None

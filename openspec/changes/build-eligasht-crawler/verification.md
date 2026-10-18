# Eligasht implementation evidence (active, preview only)

## CDP source recheck — 2026-10-18

An owned 390px Playwright context was attached to loopback CDP and immediately
parked with `cdp_small_window.small_page`; it was closed afterwards. No
operator tab, login, booking, payment or personal data was used.

The Istanbul route issued `POST api2.eligasht.com/api/tour/search` with route
codes, ISO departure/arrival dates, travel class, passenger party and only the
page's own pagination/sort/filter object. A fresh UUID `searchKey` works in an
anonymous direct request. The response first returned `isFinished:false` and
then a completed result. Its hotel row owns `room`, room stock, board and price;
the response separately owns departure and return flights and their seat counts.
The rendered continuation action is a public `div[role=button]` labelled
"انتخاب اتاق و ادامه رزرو". It opens a public hotel-information stage; the
audit stopped before any passenger, login or payment action.

The landing page itself runs the full default search and uses the completed
search response as date-specific availability evidence. On 2026-10-20 through
2026-10-23, the completed Istanbul response reported 1,201 accommodation rows,
with charter flight `remainSeat` values on both legs. The API accepts an empty
`searchKey`; a fresh UUID is also accepted. The date picker displays selectable
future days, but the source-owned stay-length control/API still needs a complete
inspection before expanding beyond the observed three-night window.

## Implemented scope

| Component | Result |
| --- | --- |
| Shared provider | `EligashtCrawler` inherits `BaseTravelCrawler`; registry identity and help are side-effect free |
| Archive | private `var/eligasht/archive.sqlite3` default path, separate from catalog |
| Transport | single pooled anonymous API client, concurrency 1, >=0.9s pacing, 20s timeout, 2 MiB response cap, 300 requests/20 minutes |
| Eligibility | completed response + positive outbound/inbound seats + positive room stock + sane numeric price |
| Price | source Toman total is converted only by its explicit party count into IRR per-person; retained as `from`, time-sensitive and confirmation-required |
| Offline mode | archive-only refresh makes zero requests |
| Tours adapter | Persian name, source-owned search facts and `ELIGASHT_TOURS_ENABLED=1` gate; default disabled |
| Refresh | gated six-hour hook uses a 75 request / 900 second shard budget |

### Current source coverage table

| Source route/date/night window | Published | Confirmed empty | Pending/failed | Reason |
| --- | ---: | ---: | ---: | --- |
| Istanbul 2026-10-20 → 2026-10-23 (observed 3 nights) | 0 | 0 | 1,201 source rows observed, not imported | staging cohort deliberately not live-imported |
| Other source route/date/night windows, next 30 days | 0 | 0 | not enumerated | stay-length discovery still unresolved |

No production or shared catalog rows were written. The private staged fixture
catalog contained one Eligasht offer and rebuilt successfully with the enabled
preview environment. This is a fixture preview, not a live catalog crawl.

## Tests and preview

- `python -m unittest tests.test_eligasht -v`: 2 passed.
- `python -m compileall -q travel_crawlers/agencies/eligasht scripts/refresh_telegram_tours.py`: passed.
- `python -m unittest discover -s tests -v`: exited 0; output contained the
  existing optional attached-Chrome Tahagasht test skip.
- Private catalog rebuild with `ELIGASHT_TOURS_ENABLED=1`: 1 product / 1 offer
  indexed; no shared catalog writes.
- Owned loopback preview: `http://127.0.0.1:8798/#tours`; 390px light/dark
  screenshots at `var/health/eligasht-preview/light.png` and `dark.png`.

## Remaining required work before owner approval

1. Observe and implement the source-owned calendar/default-search API that
   enumerates route/date/nights availability. Do not replace it with guessed
   days or fixed stay lengths.
2. Implement page-count pagination after observing the API's pageCount field;
   the provider currently rejects multi-page results rather than silently
   truncating them.
3. Recheck guaranteed/non-guaranteed price metadata, taxes and final public
   booking-entry semantics per room option; current UI text only establishes
   a time-sensitive displayed price.
4. Run a bounded live crawl against a completed manifest, report every
   published/empty/pending row and resource measurements, then stage a real
   private catalog/UI preview.

## Dynamic search correction — 2026-10-18

A parked, owned CDP page on `/tours/istanbul` made only the public
`/api/tour/search` request. No `تغییر پرواز` control or alternative-flight/date
endpoint appeared in that rendered state. The API's unfinished response carried
`result.search.searchKey`; carrying it in the follow-up poll is required. The
original `seed_windows.json` gate therefore explained the earlier **0
published** Istanbul result: no live window had been collected at all.

For 2026-10-20 → 2026-10-23, completed source pagination was 1,201 hotel rows
in three pages; both legs had `remainSeat=6`; 15 rows had positive
`remainRoom`, while 1,186 had zero room stock. The observed card explicitly
shows both «به ازای هر مسافر از 68,803,000» and «مجموع 2 مسافر از
137,606,000»، supporting the retained adult per-person normalization for this
two-adult query.

Bounded private shard-0 collection (`var/eligasht-live-fixed-20261018`, never
the shared catalog) covered all 181 planned route/date/night windows:

| Arrival | source-positive | confirmed-empty | pending | failed |
| --- | ---: | ---: | ---: | ---: |
| IST | 28 | 0 | 0 | 0 |
| AYT | 0 | 32 | 0 | 0 |
| DXB | 0 | 42 | 0 | 0 |
| KIH | 32 | 4 | 0 | 0 |
| MHD | 39 | 0 | 4 | 0 |
| **total** | **99** | **78** | **4** | **0** |

The initial pass used 650 requests / 72,052,722 bytes / 659.587 seconds /
25.945 CPU seconds / 148,124 KiB VmHWM. The resumable completion used 554
requests / 16,767,751 bytes / 515.964 seconds / 8.445 CPU seconds / 112,592
KiB VmHWM; offline normalization made 0 requests and took 30.334 seconds,
28.707 CPU seconds and 142,856 KiB VmHWM. The 24-hour four-shard design now
permits 1,300 requests and 1,800 seconds per shard, one connection, at least
0.9 seconds between attempts and a 3 MiB response cap.

A private catalog rebuilt with `ELIGASHT_TOURS_ENABLED=1` reported 177
products and 318 indexed Eligasht offers. Its loopback preview at port 8798 was
verified in one parked owned CDP page at 390px light and dark; screenshots are
ignored evidence under `var/health/eligasht-preview/eligasht-390-{light,dark}.png`.
The preview server was stopped afterwards. No service, shared catalog, env
file, systemd unit, login, booking, payment or operator tab was changed.

### Funnel audit

The staged catalog did not lose Istanbul pages: all **36,046** archived Istanbul
hotel rows were accounted for. 35,728 had `remainRoom=0`; 318 had both flight
seats and positive room stock and became the 318 accepted offers. KIH had 807
source rows, all zero-room. MHD had 7,281 source rows: 6,618 zero-room and 663
with unavailable flight seats. The 177 products represent completed search
windows (including zero-offer windows), not 177 accepted hotels. Current
product identity is still date-bound and must be reshaped to the shared
route+nights flexible-card model before production enablement.


## Availability correction (2026-10-18)

- Owned parked CDP page: the Istanbul card CTA was enabled and activated the room/flight selection state; operator tabs remained intact. A zero room count is therefore not a sold-out flag.
- The classifier now accepts `remainRoom=0` only with finished result, numeric price, positive two-leg seats and no explicit offline/sold-out state.
- Bounded streamed-page measurement: 3 requests, 2,326,305 response bytes, 3 pages, 67,080 KiB max RSS, 3.08 s elapsed.

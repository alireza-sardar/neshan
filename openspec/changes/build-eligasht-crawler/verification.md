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
| Transport | single pooled anonymous API client, concurrency 1, >=0.9s pacing, 20s timeout, 3 MiB response cap, 1,300 requests/30 minutes per shard |
| Eligibility | completed response + positive outbound/inbound seats + sane numeric price + no explicit source sold-out/offline signal; zero room count is an unknown supplier count |
| Price | source Toman total is converted only by its explicit party count into IRR per-person; retained as `from`, time-sensitive and confirmation-required |
| Offline mode | archive-only refresh makes zero requests |
| Tours adapter | Persian name, source-owned search facts and `ELIGASHT_TOURS_ENABLED=1` gate; default disabled |
| Refresh | gated six-hour hook uses a 1,300 request / 1,800 second shard budget |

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

1. Recheck guaranteed/non-guaranteed price metadata, taxes and final public
   booking-entry semantics per room option; current UI text only establishes
   a time-sensitive displayed price.
2. Merge the shared family-option projection before production enablement. The
   provider already preserves its route+nights family and date × hotel × room ×
   flight relations, but does not own a separate card UI.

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
0.9 seconds between attempts and a 3 MiB response cap. Its hard schedule cap
is 1,300 requests/run × 4 runs/day = 5,200 requests/day and 7,200 seconds/day;
the deterministic four-way assignment covers every planned window once inside
24 hours. The streamed-page follow-up measured 3 requests / 2,326,305 bytes /
3.08 seconds / 67,080 KiB VmHWM for the 1,201-row Istanbul window.

A private catalog rebuilt with `ELIGASHT_TOURS_ENABLED=1` reported 177
products and 318 indexed Eligasht offers. Its loopback preview at port 8798 was
verified in one parked owned CDP page at 390px light and dark; screenshots are
ignored evidence under `var/health/eligasht-preview/eligasht-390-{light,dark}.png`.
The preview server was stopped afterwards. No service, shared catalog, env
file, systemd unit, login, booking, payment or operator tab was changed.

### Funnel audit

Before the availability correction, the staged catalog admitted only 318
Istanbul offers because it misclassified `remainRoom=0`. After the correction,
the same archive yields: IST **36,046 source rows → 35,990 accepted, 56 invalid
price**; KIH **807 → 807 accepted**; MHD **7,281 → 6,618 accepted, 663 rejected
for unavailable flight seats**. No explicit offline or sold-out reservation
state was present in those three cohorts. The corrected private catalog has
177 source-window products and **43,415 offers**. Products retain route+nights
family metadata for the shared flexible-card projection; no agency-specific
card is added here.


## Availability correction (2026-10-18)

- Owned parked CDP page: the Istanbul card CTA was enabled and activated the room/flight selection state; operator tabs remained intact. A zero room count is therefore not a sold-out flag.
- The classifier now accepts `remainRoom=0` only with finished result, numeric price, positive two-leg seats and no explicit offline/sold-out state.
- Bounded streamed-page measurement: 3 requests, 2,326,305 response bytes, 3 pages, 67,080 KiB max RSS, 3.08 s elapsed.


## Cached interaction boundary (2026-10-18)

- Periodic source responses are the sole Eligasht network input. Normalized offers retain the selected two-leg seat counts, room capacity where the source publishes a positive count, unknown-count note otherwise, cached request party, adult per-person price row, and `price_observed_at`.
- Search projection returns the cached price observation and availability note/capacity; detail retains normalized offer, rate, accommodation and transport facts. Card UI shows the cached observation age and a sanitized confirmation link.
- `telegram_web/` has no Eligasht/API-source URL or request path; option choice uses `/api/tours/v2/*` only. Opening the explicit confirmation link is the traveller's separate navigation to the public source.

## Flight-delta corrective verification — 2026-10-19

An owned, isolated desktop CDP context was created through the existing
`127.0.0.1:9339` Chrome and parked at the lower-left immediately with
`cdp_small_window.small_page`.  It inspected public Istanbul and Kish listing
pages only, without login, traveller data, booking, payment, or operator-tab
access. Both `تغییر پرواز` panels called public `POST /api/tour/search-flights`.
The selected row had `totalPrice.amount = 0`; visible alternatives showed
`+ … بیشتر` values matching their `totalPrice` (Istanbul `+14,500`, Kish
`+86,800` toman). `adultTotalPrice` was a separate flight fare, not the package
total. Opening Istanbul's panel also called `get-tour-price`; its 135,427,400
Toman response matched the selected hotel's displayed two-adult package total.

Offline `normalize --force-normalize` against
`var/eligasht-shard0-recapture/run8/archive.sqlite3` wrote only the private
`catalog-flight-delta-v4.sqlite3`. Its run summary recorded 173 saved windows,
0 failed and HTTP metrics `requests: 0`, `response_bytes: 0`. The rebuilt
catalog has 539 cached alternative transport options and 539 price-bearing
alternative offers. Every one has a same-response selected zero baseline;
none was below its selected package baseline and none had a negative delta.
For the affected Istanbul 2026-10-23 → 2026-10-27 family, cached indicative
per-person package prices range from 51,407,650 to 1,098,410,650 toman. No
56,100-toman alternative package price remains. Across all staged Istanbul
windows the minimum is 48,091,750 toman; the source's maximum is
4,497,101,150 toman.

- `python -m unittest tests.test_eligasht -v`: 23 passed.
- `openspec validate build-eligasht-crawler --strict --no-interactive`: passed.

## Tasks 6.2–6.4 reconciliation — 2026-10-26

- **6.2 complete:** `provider.py` stores bounded room and alternative-flight
  expansions keyed to the completed search key, selected flight pair, hotel and
  room. `normalize.py` preserves selected leg datetimes, carriers, flight ids,
  baggage and seats; it keeps the source two-adult total as `per_booking` and
  a clearly derived per-person line, plus the observed enabled booking CTA
  contract. The independent 2026-10-18 re-audit passed rooms/room-board
  options, selected-flight facts, pricing basis, hotel area, CTA provenance and
  whitespace. The later signed-delta CDP observation corrected alternative
  pricing without changing those facts.
- **6.3 complete:** `store.py` promotes only complete capture generations and
  retains active plus previous complete pages. `http.py` bounds 429/5xx,
  timeout and connection retries with jitter and numeric `Retry-After`; fixture
  coverage now includes 429, 503, timeout exhaustion and invalid JSON.
- **6.4 complete:** run-8 privately visited 181 planned windows: 96 positive,
  77 confirmed-empty, 8 pending and 0 failed. Phase A used 1,568 requests,
  84,420,283 bytes and 1,446.918 seconds; Phase B used 232 requests,
  2,777,290 bytes and 285.489 seconds. The bounded run totaled 1,800 requests,
  87,197,573 bytes, 1,792.396 seconds, 66.077 CPU seconds and 311,280 KiB
  VmHWM. Offline normalization used zero network requests. The corrected
  run-8 catalog contains 539 cached alternative transports/offers with
  evidenced baselines; its focused fixture suite has 23 tests.

## Phase-1 production-readiness rehearsal — 2026-10-27

The owner approved the Eligasht preview on 2026-10-27, so task 3.2 is now
complete. Phase 2 remains deliberately open: it owns porting the shared Tours
card integration and the final release rehearsal.

`eligasht-crawler` merged production main at `4e60e25`; shared catalog
upgrade, registry, refresh-status and UI behavior came from main, with only
the Eligasht registry entry retained. The scheduled refresh is gated by
`ELIGASHT_TOURS_ENABLED=1`, assigns `floor(UTC hour / 6)` to one of four
rotating shards, and has a 2,400-request / 2,400-second source cap. It uses
one pooled anonymous client, at least 0.9-second pacing, bounded retry and
Retry-After handling; owner-approved crawl scope makes robots.txt non-gating.
It does not log in, book, or pay. A successful base pass remains `refreshed`
when bounded optional room/flight enrichment is partial; an actual crawler
failure remains `source_failed` independently of the other agencies.

The scheduled-equivalent command was run only with temporary process flags
and private `--copy-only` paths. The production catalog was opened only through
a SQLite read-only backup before copying; no production catalog, service,
environment file, or deployed process was changed. Its resumed shard-2 run
visited all 203 planned base windows: 78 positive, 101 confirmed-empty, 24
pending and zero failed. It saved 25 refreshed product bundles (179 Eligasht
products and 29,124 Eligasht offers in the copied catalog), made 1,187
requests for 23,414,236 bytes in 1,574.925 seconds, used 23.065 CPU seconds
and recorded 401,460 KiB VmHWM. Base phase used 674 requests / 18,503,702
bytes / 619.313 seconds; optional enrichment used 513 / 4,910,534 /
934.529 seconds, caching 320 room expansions and 80 flight expansions. The
additive layer had 32 room and 7 flight expansion failures; it did not block
base publication. The higher catalog-save HWM is a documented hard bound for
this phase; the separate `batch-catalog-bundle-persistence` proposal remains
the safe shared-contract remediation rather than changing catalog persistence
here.

The copied catalog's pre-existing agencies were unchanged: products
Alibaba 1,862, Arand 166, Dalahoo 1,002, Narvan 26, Tahagasht 489; offers
Alibaba 10,553, Arand 168, Dalahoo 1,042, Narvan 26, Tahagasht 1,504.

- `.venv/bin/python -m unittest discover -s tests -v`: 553 passed, 1 skipped,
  exit 0 (51.415 seconds).
- `openspec validate build-eligasht-crawler --strict --no-interactive`:
  passed.

The change remains active for phase 2 and is not deploy authorization.

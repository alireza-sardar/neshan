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

The API did **not** expose an observed endpoint that enumerates every source
permitted date and nights combination. It accepts arbitrary ISO pairs. The
collector therefore requires a source-reviewed `seed_windows.json` manifest
and refuses to invent a 30-day grid. This prevents incorrect coverage claims,
but means the required 30-day every-date/night coverage is not delivered yet.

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
| Istanbul 2026-10-20 → 2026-10-23 (observed) | not imported | not imported | not imported | no complete source-owned calendar/date+nights manifest yet |
| Other source route/date/night windows, next 30 days | 0 | 0 | not enumerated | source calendar-discovery contract unresolved |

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

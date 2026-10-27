# Alibaba Tours crawler

Alibaba is a restricted dated-offer provider. It publishes only offers backed by fresh, positive evidence from one of two reviewed public source families:

- completed hotel-package searches with exact origin, destination, dates, one owned hotel selection, an adult per-person IRR amount and an enabled room-selection identifier;
- group-tour products with reviewed narrative routes, exact future departures, nonzero source capacity, populated traveler rates and the source passenger-selection page.

Route pages, a reachable detail page, an update timestamp, generic contact links, empty searches and past departures do not establish current availability. Rejected or uncertain observations remain in the Alibaba archive with explicit reasons and never enter the current Tours surface.

## Source ownership

The hotel-package result row owns its hotel, rooms, meal plan, party-specific `personPrice`, source `totalPrice`, search expiry and exact date range. The crawler preserves the per-person and party-total values separately and does not recompute one from the other. Flight selection is still required, so it records the transport mode without inventing a carrier or segment.

For group tours, each `group_tour_dates` row owns its start/end and nested price rows. Each price item remains a separate currency component. IRR, USD and EUR components are never converted or summed. The product prose and program own route, itinerary, transport and accommodation claims. Route extraction uses reviewed deterministic rules in `route_reviews.json`; conditional excursions and connecting-flight locations are excluded, while repeated nonconsecutive itinerary visits remain in order.

Before assigning an unknown quality reason, group normalization also checks the tour's own structured movement table, transport description, stay description, retained rich-text list items and day program. `زمان و محل حرکت` / `زمان و مکان حرکت` may establish Tehran only when it explicitly says `از تهران`, names Imam Khomeini or Mehrabad airport, uses IKA, or names a reviewed Tehran meeting point. A closed transport route such as `تهران - اصفهان - تهران` also establishes the origin and ordered middle destination. An isolated `بازگشت به تهران` remains insufficient; it establishes Tehran only together with an explicit round-trip transport claim. Every accepted narrative fact keeps the source phrase and component/item path as evidence. Written night counts and rich-text lodging claims are accepted only when the same tour explicitly owns the stay; vehicle nights are not hotels.

Group discovery mirrors `/gtours/all`: it computes the strict future-start boundary from the run clock, applies no `position` or capacity filter, requests 100 cards per page and follows every advertised `pageCount`. Capacity is classified only after capture. A date-level capacity overrides the product capacity when published; the observed API currently publishes only product capacity, so each date uses that explicit product value. Zero-capacity and past dates remain archived with separate choice reasons, while a tour can stay current through an independently eligible sibling date. Fresh completed listing membership prevents an older removed group row from leaking back into publication.

Unknown source facts stay unknown. The unified search adapter resolves only reviewed exact place aliases and separately exposes source-published destination countries as visited regions. An unresolved itinerary stop remains visible as source text but does not become an exact place-filter match.

## Runtime and private data

The provider inherits `BaseTravelCrawler` and is registered in the shared registry. Recurring collection uses one anonymous pooled `aiohttp` connection with concurrency one, at least 0.9 seconds between requests, a 15-second request timeout, one bounded transient retry, a 4 MiB decoded-response cap, and operation request/time budgets. It accepts only reviewed Alibaba public HTTPS paths and does not reuse browser cookies or persist transient search keys.

Raw evidence, frontier checkpoints and decisions live in `var/alibaba/archive.sqlite3`; normalized development output lives separately in `var/alibaba/catalog.sqlite3`. Both are private and ignored. Each completed window owns its exact accepted unit identifiers. Current normalization reads only completed-window membership observed within 24 hours and inside the 30-day publication horizon, so rows absent from a later result remain historical evidence without returning to current search. Archive-only normalization performs zero network requests, including forced renormalization.

Every dated hotel result remains an independent archive row. Normalization groups only rows with the same exact route, source hotel identity and stay duration into one bounded product; each date, searched room party, source room/board label and price remains an owned offer. A hotel with a different source identifier remains separate even when its display name matches another row. Compatible products publish a route + stay `card_family_id`, so projection `offer-search-14` keeps every owned row for same-offer filtering but returns one compact route + stay card. Unrated accommodation remains available but is excluded from the numeric star range, and total and filter-matched option counts remain distinct. Its offline card/date/accommodation aggregates and composite option indexes avoid scanning tens of thousands of family rows per interaction; the shared options API supports date-first and hotel-first browsing, returns at most 20 compatible accommodation/rate rows per page, and loads the chosen product's complete owned facts. Different stay lengths remain separate cards.

Group-tour traveler rows remain separate source-owned offers for each departure. The safe projection exposes their source label, traveler category, age range, bed and occupancy semantics, mixed-currency components, capacity and observation time to the shared offline party calculator. The calculator sums each currency independently and never calls Alibaba as passenger counts change. Dynamic-package prices retain their fixed two-adult search constraint and are never extrapolated to another party.

```bash
.venv/bin/python -m travel_crawlers.agencies.alibaba.cli crawl \
  --db var/alibaba/archive.sqlite3 \
  --catalog var/alibaba/catalog.sqlite3 \
  --max-requests 300 --seconds 1200 --max-total-bytes 100663296 --delay 0.9

.venv/bin/python -m travel_crawlers.agencies.alibaba.cli normalize \
  --db var/alibaba/archive.sqlite3 \
  --catalog var/alibaba/catalog.sqlite3 --force-normalize

.venv/bin/python -m travel_crawlers.agencies.alibaba.cli status \
  --db var/alibaba/archive.sqlite3
```

The default and scheduled refresh are intentionally bounded. The reviewed candidate inventory contains 12 exact source-owned pairs: the 11 sitemap destination pages whose searches resolved to exact Tehran routes (Antalya, Istanbul, Isfahan, Kish, Moscow, Dubai, Marmaris, Singapore, Ramsar, Tbilisi and Northern Cyprus), plus the independently qualified Isfahan–Kish route. For each route, the crawler reads the no-date default and the same anonymous `calender-events` feed used by the page, derives the finite set of exact promoted stay lengths, then queries the no-price timetable for each distinct value over the next 30 days. It retains each exact check-in/checkout, nights, minimum observed person price, `isSearchable` and `hasAnyAvailableItem` flags. A zero result for one date and stay length is a window result, never proof that the route is empty.

Full hotel searches are the expensive stage. Every scheduled run selects one of four persisted date + stay-length shards across all 12 routes; the stable pair hash spreads different durations on the same check-in across the day. The six-hour schedule therefore attempts every positively available or explicitly promoted exact pair within 24 hours. The complete today-through-day-30 horizon can enter publication. Calendar/timetable refresh is staggered over the same four runs: three assigned routes are refreshed per run and successful checkpoints for the other routes may be reused only while younger than 24 hours. Missing metadata remains unpublished until its assigned shard; deployment warms all metadata and result shards before enablement. A timetable row qualifies directly only with valid check-in/checkout dates, positive matching accommodation nights, positive observed price and `hasAnyAvailableItem=true`. An exact promoted calendar choice may trigger a full-result check but cannot publish unless the completed result is nonempty. Zero-night/zero-price placeholders remain rejected evidence. Immediate retries reuse exact completed or empty windows younger than six hours and retry only failed, pending or newly appeared pairs. The common operation limits are one active pooled request, at least 0.9 seconds pacing, 300 requests, 1200 seconds, 4 MiB per response and 96 MiB decoded bytes in total. Completed/empty/failed/deferred windows remain distinct. Every source row is either archived as an accepted package row or as a rejected row with a reason; accepted plus rejected must equal the source result count.

For each exact package window, the archive records the requested origin, destination, dates, nights and two-adult room party together with the chunk flag, poll attempts, completion flag, final result flag, source error code and row/count reconciliation. Alibaba can return a finished, count-reconciled result with populated `plpItems` while `hasResult=false`; those owned rows are accepted and the contradictory flag is retained as provenance. A finished response with zero rows and zero count is an evidenced empty result. Different stay lengths remain separate route + hotel + nights products and never share a price. A route page that offers only nearby dates or different stay lengths does not make another exact requested window available.

The production scheduler invokes this plan only when `ALIBABA_TOURS_ENABLED=1`. Group listing/details refresh on an independent 18-hour cadence. A package window not refreshed within 24 hours automatically leaves publication. Alibaba's roughly 20-minute result-cache expiry is retained in provenance but is not treated as offer expiry and does not cause a faster crawl. The amount remains indicative, shows its observation time and links to Alibaba for confirmation during the 24-hour evidence window.

## Unified Tours gate

`ALIBABA_TOURS_ENABLED=1` enables projection and publication for a private staged catalog. The default is off. The generic v2 UI reads the Persian label `علی‌بابا` from registry metadata and contains no Alibaba-specific rendering branch. Production publication requires owner approval, a fresh bounded refresh into the intended private archive/catalog workflow, a projection rebuild, verification, and an authorized service rollout.

Mixed-currency choices remain separate and display in a deterministic order: toman/IRR, USD, then EUR. Group detail choices use the source rate label, such as `بزرگسال در اتاق دوتخته` or `بزرگسال در اتاق یک تخته`, rather than inventing a hotel or board difference. The group API publishes numeric components but no price-guarantee field, so they are indicative and require confirmation. Hotel `isPriceGuaranteed=false` likewise produces `قیمت لحظه‌ای هر نفر — قابل تغییر`; only an explicit true value may be described as firm. Observation time, raw flag and roughly 20-minute source expiry remain in provenance.

## Verification

```bash
.venv/bin/python -m unittest tests.test_alibaba -v
.venv/bin/python -m unittest tests.test_alibaba tests.test_travel_crawlers \
  tests.test_travel_catalog tests.test_unified_tours_v2 -v
.venv/bin/python -m unittest discover -s tests -v
openspec validate build-alibaba-dated-tours --type change --strict --no-interactive
openspec validate --specs --strict --no-interactive
```

The current source observation, bounded crawl measurements, acceptance/rejection counts and preview evidence are recorded in the active OpenSpec change `build-alibaba-dated-tours`. Do not treat those bounded counts as exhaustive or as a promise that inventory remains available after the recorded check.

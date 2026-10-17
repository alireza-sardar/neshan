# Alibaba Tours crawler

Alibaba is a restricted dated-offer provider. It publishes only offers backed by fresh, positive evidence from one of two reviewed public source families:

- completed hotel-package searches with exact origin, destination, dates, one owned hotel selection, an adult per-person IRR amount and an enabled room-selection identifier;
- group-tour products with reviewed narrative routes, exact future departures, nonzero source capacity, populated traveler rates and the source passenger-selection page.

Route pages, a reachable detail page, an update timestamp, generic contact links, empty searches and past departures do not establish current availability. Rejected or uncertain observations remain in the Alibaba archive with explicit reasons and never enter the current Tours surface.

## Source ownership

The hotel-package result row owns its hotel, rooms, meal plan, party-specific `personPrice`, source `totalPrice`, search expiry and exact date range. The crawler preserves the per-person and party-total values separately and does not recompute one from the other. Flight selection is still required, so it records the transport mode without inventing a carrier or segment.

For group tours, each `group_tour_dates` row owns its start/end and nested price rows. Each price item remains a separate currency component. IRR, USD and EUR components are never converted or summed. The product prose and program own route, itinerary, transport and accommodation claims. Route extraction uses reviewed deterministic rules in `route_reviews.json`; conditional excursions and connecting-flight locations are excluded, while repeated nonconsecutive itinerary visits remain in order.

Unknown source facts stay unknown. The unified search adapter resolves only reviewed exact place aliases and separately exposes source-published destination countries as visited regions. An unresolved itinerary stop remains visible as source text but does not become an exact place-filter match.

## Runtime and private data

The provider inherits `BaseTravelCrawler` and is registered in the shared registry. Recurring collection uses one anonymous pooled `aiohttp` connection with concurrency one, at least 0.9 seconds between requests, a 15-second request timeout, one bounded transient retry, a 4 MiB decoded-response cap, and operation request/time budgets. It accepts only reviewed Alibaba public HTTPS paths and does not reuse browser cookies or persist transient search keys.

Raw evidence, frontier checkpoints and decisions live in `var/alibaba/archive.sqlite3`; normalized development output lives separately in `var/alibaba/catalog.sqlite3`. Both are private and ignored. Archive-only normalization performs zero network requests, including forced renormalization.

Every dated hotel result remains an independent archive row. Normalization groups only rows with the same exact route, source hotel identity and stay duration into one product; each date, searched room party, source room/board label and price remains an owned offer in that product's detail picker. A hotel with a different source identifier remains separate even when its display name matches another row. Search indexes one representative per grouped product, unions its eligible dates and uses a same-currency starting price when option prices differ. This stored shape requires projection `offer-search-9` or later.

```bash
.venv/bin/python -m travel_crawlers.agencies.alibaba.cli crawl \
  --db var/alibaba/archive.sqlite3 \
  --catalog var/alibaba/catalog.sqlite3 \
  --max-requests 120 --seconds 300 --delay 0.9

.venv/bin/python -m travel_crawlers.agencies.alibaba.cli normalize \
  --db var/alibaba/archive.sqlite3 \
  --catalog var/alibaba/catalog.sqlite3 --force-normalize

.venv/bin/python -m travel_crawlers.agencies.alibaba.cli status \
  --db var/alibaba/archive.sqlite3
```

The default and scheduled refresh are intentionally bounded. They collect the currently published group-tour API page and six exact hotel-package searches: four-night trips departing 14 and 28 days ahead for the reviewed Isfahan–Kish, Tehran–Istanbul and Tehran–Dubai route pages, using the observed two-adult party. A completed zero-result window is retained as empty; drift, failed polling or an incomplete result makes the Alibaba refresh step fail. This is a rolling representative cohort, not an exhaustive crawl of every route/date/party combination. Broader scopes require their own qualification evidence and bounded design.

The production scheduler invokes this plan only when `ALIBABA_TOURS_ENABLED=1`, with one pooled request at a time, at least 0.9 seconds pacing, at most 160 requests and 600 seconds. Its six-hour timer runs inside the catalog's 24-hour freshness ceiling. A package's shorter source result expiry still bounds that offer, so the UI must not retain an expired price merely because the listing check is less than 24 hours old.

## Unified Tours gate

`ALIBABA_TOURS_ENABLED=1` enables projection and publication for a private staged catalog. The default is off. The generic v2 UI reads the Persian label `علی‌بابا` from registry metadata and contains no Alibaba-specific rendering branch. Production publication requires owner approval, a fresh bounded refresh into the intended private archive/catalog workflow, a projection rebuild, verification, and an authorized service rollout.

Mixed-currency choices remain separate and display in a deterministic order: toman/IRR, USD, then EUR. Group detail choices use the source rate label, such as `بزرگسال در اتاق دوتخته` or `بزرگسال در اتاق یک تخته`, rather than inventing a hotel or board difference.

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

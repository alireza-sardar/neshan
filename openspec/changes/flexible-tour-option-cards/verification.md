## Verification

Verified on 2026-10-18 in the isolated `alibaba-crawler` worktree. No production catalog, service, environment file or operator-owned Chrome tab was changed.

### Projection and real-data coverage

- Private catalog rebuild: `ALIBABA_TOURS_ENABLED=1 ... scripts/rebuild_tour_search.py --catalog var/alibaba/preview-catalog-family.sqlite3` rebuilt 3,572 products and indexed 47,935 owned offer rows; Tahagasht, Dalahoo and Alibaba all reported `ready` on `offer-search-11`.
- Rebuild resources: 70.46 s wall, 66.08 s user CPU, 3.52 s system CPU, 166,268 KiB peak RSS.
- Alibaba search now returns 48 sellable cards. The Isfahan→Kish cohort returns two cards by stay length: 3 nights has 587 matching offers, 9 dates and 79 hotels; 4 nights has 506 offers, 7 dates and 79 hotels. The evidence rows remain independently stored.
- The largest measured Istanbul card (5 nights) contains 19,285 matching offers, 28 dates and 778 hotels. Three options requests took 2,136 / 2,608 / 4,038 ms (2,608 ms median); the selected nearest date had 492 hotels, the page returned 20, and the response was 108,581 bytes. The measuring process peaked at 74,612 KiB RSS.
- Default top 20: 9 Tahagasht, 7 Dalahoo, 4 Alibaba. Istanbul top 20: 18 Tahagasht, 2 Alibaba. No cross-agency grouping occurs.

### Automated checks

- Focused Python suite for unified v2, agency previews and Alibaba: 93 tests passed. The first invocation intentionally demonstrated that setting the preview enablement environment globally changes tests which assert Alibaba is default-off; the authoritative rerun used the normal environment and passed.
- `node tests/unified_tours_ui.test.cjs`: passed.
- Baseline: `.venv/bin/python -m unittest discover -s tests -v`: 573 passed, 1 attached-CDP unit skipped by its documented opt-in; 47.362 s test time, 49.16 s wall, 408,736 KiB peak RSS.
- `openspec validate flexible-tour-option-cards --strict`: passed.
- `openspec validate --specs --strict`: passed after the final implementation.

### Attached-browser preview

The owned parked CDP context opened `http://127.0.0.1:8798/#tours` at 390 px in light and dark and at 320 px in light. The check made 60 v2 API observations with zero HTTP failures, preserved every pre-existing operator tab, and confirmed no page-level horizontal overflow. It covered Alibaba Istanbul and Isfahan→Kish cards, date-first selection, hotel-first selection, 20-row lazy hotel pages, exact offer summary/sticky CTA, Alibaba group tours, Tahagasht shared cards, filters, places and mixed ranking. The checker used 0.58 Python CPU seconds and 49,176 KiB peak RSS over 50.30 s wall; server query work is measured separately above.

Screenshots and the sanitized check report are under ignored private evidence path `var/health/alibaba-front/`, including `isfahan-kish-card-390-{light,dark}.png`, `option-date-strip-390-{light,dark}.png`, `option-hotel-list-390-{light,dark}.png`, `option-hotel-first-390-{light,dark}.png`, `option-offer-summary-390-{light,dark}.png`, `alibaba-istanbul-card-390-{light,dark}.png`, `tahagasht-shared-card-390-{light,dark}.png`, `group-detail-390-{light,dark}.png`, `mixed-agencies-390-{light,dark}.png`, `istanbul-top20-390-{light,dark}.png`, `isfahan-kish-card-320-light.png` and `option-hotel-list-320-light.png`.

### Limits

This is a private preview of the current bounded Alibaba archive, not a production deployment or exhaustive statement about all source inventory. Alibaba remains default-off. The 256 KiB response ceiling and 20-row page bound passed. The earlier 2.61 s option median was removed by the materialized option projection documented below. The active change remains unarchived until owner/controller approval.

### Traveler-party calculator follow-up

- Alibaba group normalization now preserves the five source traveler labels, ages, bed semantics (`with_bed` / `without_bed` / unknown), twin/single occupancy, source order and explicit date capacity with field-level evidence. Dynamic packages retain `fixed_count=2`; the UI displays the fixed-party explanation and never extrapolates it.
- Projection `offer-search-12` exposes only normalized safe party facts. A selected Vietnam date returned 5 lines and coherent capacity 20 in 12,644 bytes; a warm direct options read took 114.84 ms. The private rebuild processed 3,735 products / 47,935 owned offers in 60.33 s wall, 59.84 s CPU and 165,636 KiB peak RSS.
- The shared JavaScript calculator reproduced all five owner-observed totals from `tests/fixtures/alibaba/group-vietnam-prices.json`, including the final `645,000,000` toman + `7,840` USD result. Exact decimal sums occur per currency, IRR is converted to displayed toman only after summing, at least one adult is retained, and known capacity blocks increments. No agency request occurs when a stepper changes.
- A private catalog audit found coherent multi-line departure groups for Alibaba (86), Tahagasht (144) and Arand (12), so those agencies can use the generic calculator where a selected option owns those lines. Current Dalahoo and Narvan bundles expose only `unspecified` single/base lines and therefore remain unsupported instead of receiving inferred child/infant prices.
- Focused Python integration checks passed 83 tests, the Node formatter/calculator suite passed, and the final isolated baseline passed 576 tests with 1 opt-in attached-CDP unit skipped (49.841 s test time; 51.28 s wall, 36.66 s CPU, 408,944 KiB peak RSS).
- The owned parked CDP check at 390 px passed in light and dark, made 68 v2 API observations with zero errors, preserved operator tabs and observed zero API requests during passenger changes. Both `vietnam-party-calculator-390-light.png` and `vietnam-party-calculator-390-dark.png` show the final total, per-type breakdown, indicative price kind, observation age and capacity. The final full preview sweep used 0.74 s Python CPU, 50,120 KiB peak RSS and 76.90 s wall.

### Cached-only interaction boundary

- Both Mini App Tours renderers removed the interactive live-quote form, and the unified adapter no longer exposes or calls the legacy quote endpoint. The authenticated backend endpoint remains unchanged for compatibility outside the Mini App.
- Details identify the facts as periodically cached, retain the price observation age, and provide the public agency source link for confirmation. Date/hotel/room/flight selection and traveler totals operate only on catalog/projection responses; missing combinations stay unknown until a later scheduled refresh.
- `tests.test_unified_tours_ui` statically rejects `/quote`, quote form functions and the legacy adapter request path in runtime Tours assets. The parked CDP sweep observed 68 successful catalog API responses, no `/quote` request, and zero request count change across passenger stepper interactions.
- Focused crawler, projection and UI checks passed 51 tests. The final baseline passed 577 tests with 1 documented opt-in attached-CDP skip in 46.785 s test time (48.17 s wall, 29.39 s user CPU, 4.95 s system CPU, 408,452 KiB peak RSS).
- `openspec validate flexible-tour-option-cards --strict` and `openspec validate --specs --strict` passed; all 29 canonical specs validated.

### Hundred-thousand-offer projection follow-up

- The worker_1 Eligasht preview catalog was inspected read-only at `catalog-zero-room-fixed.sqlite3`: 43,415 offer rows, 177 products and an approximately 36,000-row Istanbul cohort. It remained on its older projection and was not modified. The private Alibaba preview held 47,935 rows, so the expected combined deployment scale exceeds 90,000 rows before further refresh growth.
- Before `offer-search-13`, the 47,935-row Alibaba preview took 3,393.7 ms cold / 1,487.4 ms warm for default search and 5,470.8 / 1,953.2 ms for Istanbul. A 19,747-row Istanbul family took 2.9–4.0 seconds for a date-first option page. Profiling identified request-time family grouping/window sorting, Python accommodation sorting, decimal collation and repeated freshness-transition scans as the dominant work.
- A private ignored stress catalog duplicated normalized safe Alibaba projection evidence to 138,527 offer rows and 138,535 offer/departure option rows. It contained 429 global cards and a 59,241-row largest family. This fixture tests row volume and query shape only; it is not source-coverage evidence and is not committed.
- `offer-search-13` added card/facet summaries plus date and accommodation-axis representatives; `offer-search-14` retains that layout while excluding unrated accommodation from star ranges and preserving total versus matched option counts. Incremental writes mark the snapshot dirty and use the authoritative fallback; the periodic refresh performs one offline transactional rebuild. The final materialization-only rebuild of the 138,527-row fixture used 38.32 s wall, 37.74 s CPU and 66,984 KiB peak RSS.
- `scripts/benchmark_tour_option_scale.py` is a read-only threshold check. With 20 samples, default search measured 156.694 ms cold / 151.517 ms p50 / 164.286 ms max; Alibaba-only search 123.496 / 106.333 / 123.496 ms; Istanbul 164.878 / 112.552 / 164.878 ms. Date-first option paging measured 16.715 ms cold / 14.235 ms p50 / 31.956 ms max with a 118,151-byte response. Hotel-first measured 18.872 / 19.106 / 23.396 ms with 119,017 bytes. A repeat after agency-scoped facet materialization remained within the same bounds (search max 165.228 ms; option max 26.008 ms).
- The final isolated 20-sample process used 8.70 s wall, 8.58 s CPU and 84,396 KiB peak RSS. Every search stayed below the 1,000 ms target, every 20-row option page stayed below 300 ms and both responses stayed below 256 KiB. The run is single-process local SQLite, not a concurrent load test.
- The authoritative rerun after agency-scoped facets and incompatible-agency suppression measured default / agency / Istanbul search maxima of 177.942 / 110.411 / 119.236 ms. Date-first / hotel-first option maxima were 12.043 / 14.570 ms; payloads were 118,151 / 119,017 bytes. The process used 7.308 s wall, 7.262 s CPU and 75,476 KiB peak RSS.
- Focused projection, ranking, place, refresh and Alibaba checks passed 115 tests. The Node unified UI suite passed. The final complete baseline passed 577 tests with one documented opt-in CDP test skipped (51.81 s wall, 37.73 s CPU and 410,928 KiB peak RSS). Strict validation passed for the active change and all 29 canonical specs.

### Controller option-card polish

- Projection `offer-search-14` excludes zero/unrated accommodation from numeric star ranges while retaining every option, and carries the unfiltered option total beside the coherent filter-matched count. The UI therefore emits separate date and hotel chips, omits the current Jalali year only when both range endpoints are in that year, suppresses duplicated title duration, and names a matched subset only when it is smaller than the full card.
- The shared display formatter maps `RO`, `BB`, `HB`, `FB`, `AI` and `UAI` to Persian. Hotel rows and detail omit zero/unknown stars, transport sections require at least one actual operator/service/time fact, and the sticky action uses a two-line price block plus fixed-width CTA.
- The mobile detail dialog owns the 390×844 and 320×844 viewport while open. The document scroll is locked and automated assertions confirmed that page width, dialog width and dialog scroll width do not exceed the viewport. `option-hotel-list-390-{light,dark}.png` and `option-hotel-list-320-light.png` are viewport captures rather than element/full-page captures.
- The rebuilt private 47,935-offer catalog processed 3,735 products in 84.43 s wall / 73.43 s user CPU / 10.17 s system CPU with 167,788 KiB peak RSS. A repeat was 87.59 s and 166,740 KiB. This full rebuild remains above the approximate 100 MiB goal because it revalidates normalized bundles within the agency transaction; the materialized 138,527-row card/option phase alone used 66,784 KiB. This is an explicit remaining resource limitation, not reported as passing.
- The final 138,527-offer read benchmark passed: default search p50/max 73.177/105.500 ms, Alibaba search 18.562/31.427 ms, and Istanbul search 20.587/31.174 ms. Date-first option paging measured 6.412/13.709 ms and hotel-first 9.734/12.829 ms; payloads were 118,151 and 119,017 bytes. The 20-sample process used 86,688 KiB peak RSS.
- Istanbul has 108 cards: 106 Tahagasht and exactly 2 Alibaba cards (4-night and 5-night families). Every result has an exact destination match and score 1.0. The fair `best` order normalizes each agency position by its available card volume, spreads repeated titles, and uses registry order only as a deterministic tie-break; it places the two Alibaba cards at positions 3 and 7, then necessarily fills the other 18 top-20 slots with Tahagasht. No missing Alibaba cards or unknown-field penalty causes the 18/2 mix.
- The final owned parked-CDP sweep passed at 390 px light/dark and 320 px light. It made 70 v2 API observations with zero errors, preserved all operator tabs, observed the verified Vietnam total without agency requests, and used 38.95 s wall / 0.61 s Python CPU / 49,632 KiB peak RSS. Screenshots and `ui.json` are under ignored `var/health/alibaba-front/`.
- Focused Python checks passed 83 tests and the Node UI suite passed. The complete baseline passed 577 tests with one documented opt-in attached-CDP skip in 48.652 s test time (50.25 s wall, 31.44 s user CPU, 5.08 s system CPU, 407,860 KiB peak RSS). Strict validation passed for the active change and all 29 canonical specs.

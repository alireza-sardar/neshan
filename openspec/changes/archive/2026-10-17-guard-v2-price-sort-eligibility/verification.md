## Read-only incident audit

At 2026-10-17 10:03 UTC, an isolated `UnifiedTours` read of `var/travel-catalog/catalog.sqlite3` with the enabled agency flags reproduced the reported top-12 `quote_required`/null result for `destination_ids=["place:ist"]` under `price_asc` and `price_desc`, relaxed and strict. The projection held **342** stored `place:ist` rows, **87** with `price_irr`. All 87 priced rows had `qualified=0` and `checked=NULL`. The eligible query returned **255** rows, **zero** with `price_irr`. The null-first page is therefore not a reversal of eligible priced and unpriced offers in this database. `_select` requires positive destination evidence, and `_base` excludes unqualified and unchecked rows. The direct authenticated production API was not called; the controller should compare catalog paths/snapshots if its 87 count was intended to mean *eligible* offers.

## Implementation and checks

- `travel_crawlers/search_v2.py`: the price sort uses an explicit null-last `CASE`, then decimal ascending/descending order and stable result ID. It retains active-filter match tiers and leaves departure/duration sort expressions unchanged. This is order-equivalent to the old SQLite `IS NULL` key; `RANKING_VERSION` and projection version remain unchanged.
- `tests/test_unified_tours_v2.py`: current source-shaped offers with two indicative IRR bases and one unpriced quote verify both price directions in strict and relaxed mode, cursor paging, and independent departure/duration orders. A stored historical priced offer remains excluded.
- `.venv/bin/python -m unittest tests.test_unified_tours_v2 tests.test_tours_v2_contract_gaps -v`: **36 passed** in 0.944 s.
- `.venv/bin/python -m unittest discover -s tests -v`: **522 tests**, **1 skipped**, **0 failures** in 35.843 s. The skip is the existing `TAHAGASHT_TEST_CDP` browser test.
- `openspec validate guard-v2-price-sort-eligibility --type change --strict --no-interactive`: valid. `openspec archive guard-v2-price-sort-eligibility --yes` synchronized the delta. The CLI warned that the archive/commit task was still unchecked at invocation; no implementation or verification task was incomplete, and the archived checklist was completed after synchronization. `openspec validate --specs --strict --no-interactive`: **29/29 passed**. `git diff --check`: passed.

No network requests, source crawl, CDP window, shared-catalog write, service restart or deployment occurred. The changed SQL does not make the 87 historical prices current; that would require separate positive source evidence and qualification work.

# Verification — fair unified Tours ranking

## Delivered behavior

The v2 `best` order now counts only active matched predicates. A requested date range gives evidenced in-range fixed/window dates the next tie-break; an exact comparable IRR base receives a tie-break only when a price bound is active. Equal-relevance agencies are interleaved by capped square-root proportional weight. Within each agency tier, the first card for each normalized short title precedes repeated-title cards, without merging source executions. Additive `same_title_count` and `same_title_position` make the repetition visible to clients while preserving `total`, offer IDs and the existing agency+tour UI grouping. Explicit price, departure and duration SQL sorts are unchanged.

The reader's ranking marker changes `catalog_version`, invalidating pre-change cursors through the existing 409 response. The stored projection remains `offer-search-4`; no shared catalog write or rebuild was performed.

## Shared-catalog top-20 audit

Read-only `UnifiedTours.search(SearchFilters(..., limit=20))` against `var/travel-catalog/catalog.sqlite3` on 2026-10-12. The catalog held 965 eligible offers (852 Tahagasht, 113 Dalahoo) in both observations. Before code version `7481953ef0dad02d41a12e60`; after reader-ranking version `74bca4597dc051fc4426677d`. Counts are results on the first page, not inventory or an exhaustive crawl.

| Request (`sort=best`) | Before Tahagasht / Dalahoo | After Tahagasht / Dalahoo | Total matches |
| --- | ---: | ---: | ---: |
| No filters | 0 / 20 | 15 / 5 | 965 |
| Origin city `place:thr` | 0 / 20 | 15 / 5 | 885 |
| Date 2026-10-15 through 2026-11-01 | 0 / 20 | 8 / 12 | 911 |
| Price max 50,000,000 IRR | 0 / 20 | 0 / 20 | 630 |
| Query `تور` | 4 / 16 | 15 / 5 | 868 |

The price-constrained first page legitimately remains Dalahoo-only: exact comparable rates meet the requested price evidence while many Tahagasht rates are unknown/indicative. With no date filter, the observed first 20 included 15 Tahagasht `on_request` and five Dalahoo fixed offers; flexible dates were not globally demoted. The first default page did not repeat Dalahoo's `دالاهو در جهان کتاب` or `شب سینما` short title. Those execution pages differ in program text and dates, so the reader did not merge them.

## Tests and resources

- `.venv/bin/python -m unittest tests.test_tours_v2_ranking tests.test_unified_tours_v2 tests.test_registry_driven_tours -q`: 35 tests, OK.
- `.venv/bin/python -m unittest discover -s tests -v`: 423 tests, OK; one optional attached-CDP Tahagasht DOM test skipped because `TAHAGASHT_TEST_CDP` is unset. New tests cover proportional two- and three-agency mixes, price/date tiers, distinct same-title paging, stable and old-version cursors, and the four explicit sort meanings.
- `.venv/bin/python scripts/benchmark_tour_search.py --samples 120 --output openspec/changes/fair-unified-tours-ranking/benchmark.json`: 120 sequential in-process HTTP searches and 120 meta requests with fixture auth, 10 cold search cases, isolated disposable app state, shared catalog read-only, zero upstream requests, one database worker. Search p95 123.765 ms (<500 ms); meta p95 9.049 ms (<200 ms); cold search p95 314.688 ms, cold meta 173.977 ms. Elapsed 10.978 s, process CPU 10.784 s, peak RSS (`/proc/self/status` VmHWM) 124244 kB. The earlier registry-change benchmark reported search p95 49.219 ms and peak RSS 101640 kB on the same 965-offer catalog; these are separate single-process runs, so the difference is indicative, not a paired controlled latency comparison.
- `git diff --check`: clean. `openspec validate fair-unified-tours-ranking --type change --strict --no-interactive`: valid.

The local benchmark does not measure deployed latency, concurrency, browser UI or upstream source health. This is a saved-catalog ranking change, not an agency crawler/source interpretation change; no source CDP observation was required or performed. The v2 flag remains off and no service was restarted or deployed. A phone-width live UI check belongs to the controller's post-deploy smoke pass.

# Verification — Tours v2 integration gaps

Observed 2026-10-12 UTC. The implementation was tested on an isolated SQLite backup of the shared catalog. The shared catalog and deployed service were not changed.

## Source observation and bounded scope

- Attached Playwright to the existing operator Chrome at loopback port 9339 under the shared `BrowserLane` lock. Created one owned context/page, closed only those resources, and left two pre-existing operator pages in place. The guard allowed only HTTPS documents/assets from Tahagasht and its CDN; other requests were aborted. No response bodies, cookies, auth headers or private query parameters were retained.
- The public Tahagasht Istanbul embassy-fingerprinting category returned HTTP 200 with one matching card. Its visible subtitle was “ترکیب تمامی ایرلاین ها”, duration “تعداد شب انتخابی”, default airline image, online-booking modal button, and public origin/destination codes THR/IST with package-search flag 1. Clicking the button opened the search modal. Observed document GET and source XHR paths `/web_api/config.php` (GET), `/inc/templates/calendar.input.php` (GET), `/web_api/predefined_airports.php` (POST). No date/party quote request or live inventory was made or inferred.
- A second Istanbul category navigation errored in the bounded attempt; its current rendered state was not established. Duplicate presentation evidence comes from separate category records in the saved source-linked bundle, all with the same dated-search item key and equivalent public offer facts. This establishes detail consolidation for that product only, not that every similar title is identical.
- Browser observation runs took 5.58 s and 18.29 s respectively. Browser/Chrome CPU and RSS were not measured. The second run admitted one document plus three identified XHR requests; asset counts were not measured.

## Catalog and contract checks

- Before rebuild, the saved `offer-search-3` projection had 818 qualified Tahagasht offer rows with null date kind and 34 fixed rows. This was an unexpired-agnostic `qualified=1` scan. The new isolated `offer-search-4` projection, using the fresh current-offer rule at measurement time, had Tahagasht 852 rows: on_request 462, fixed 34, unknown 356; Dalahoo 113 fixed. The 356 unknown Tahagasht rows were unscoped offers whose products had fixed (47) or window (309) schedules; fixed/window ownership was not assigned by guesswork.
- An actual saved Istanbul embassy-fingerprinting product had seven qualified source card offers and one v2 detail choice with seven `offer_ids`; its date kind was `on_request`. Distinct price fixture cards stayed separate. V1 normalized offers remained seven.
- On the isolated real projection, `/places` service lookup for `تهران` returned three items, first `place:thr` with count 859, without a null-parent error. A direct authenticated HTTP regression covers the formerly failing route. Reviewed default flight/airline assets were generic on all 852 current Tahagasht rows; Dalahoo had no card images in this cohort. This is image-type evidence, not an assertion of complete destination-photo coverage.
- Existing per-offer `quote_inputs` already supplies origins, party/date constraints and dynamic selection hints. The focused test verified it remains in v2 detail; no second v1 detail read or quote API change is needed.
- Zero-count facets include all reviewed canonical places, finite trip/duration/transport/availability and whole-star choices, plus source-observed meal plans and noninteger stars. Unknown free-text meal plans cannot be enumerated before observation. The test checked zero-count `place:tbz` and required availability choices.
- A mismatched projection returned HTTP 503 with `code=projection_rebuild_needed` and `rebuild_needed=true`; a v1 route still responded. The shared catalog remains on `offer-search-3` until the controller deploys the matching reader and runs the documented rebuild.

## Tests and resource measurements

- `.venv/bin/python -m unittest tests.test_tours_v2_contract_gaps tests.test_unified_tours_v2 tests.test_tours_v2_followup -v`: 40 passed, 1.243 s.
- `.venv/bin/python -m unittest discover -s tests -v`: 400 run in 42.802 s; 399 passed, 1 skipped. The skipped existing Tahagasht CDP opt-in test is not counted as a pass. The bounded source observation above is a separate live check.
- `openspec validate close-tours-v2-integration-gaps --type change --strict --no-interactive`: valid before archive.
- `openspec archive close-tours-v2-integration-gaps --yes`: archived and synchronized three modified canonical requirements. `openspec validate --specs --strict --no-interactive`: 27 passed, 0 failed; `openspec list`: no active changes.
- Isolated SQLite backup, then `/usr/bin/time -v .venv/bin/python scripts/rebuild_tour_search.py --catalog /tmp/neshan-v2-integration-catalog.sqlite3`: 1,381 products and 2,402 offers indexed; Tahagasht and Dalahoo both ready; 8.80 s wall, 5.49 s user CPU, 3.17 s system CPU, peak RSS 101,132 KiB (98.8 MiB). Upstream requests 0. This is a local rebuild workload, not deployed service or crawler cost.
- `.venv/bin/python scripts/benchmark_tour_search.py --catalog /tmp/neshan-v2-integration-catalog.sqlite3 --samples 120 --output /tmp/neshan-v2-integration-benchmark.json`: 120 HTTP searches p50 15.024 ms/p95 37.120 ms/max 45.434 ms; 120 meta calls p50 4.340 ms/p95 6.001 ms/max 6.410 ms. Nine cold search shapes p95 127.978 ms/max 156.119 ms; cold meta 73.780 ms. Process wall 3.628 s, CPU 3.614 s, peak RSS 101,216 kB. One local SQLite worker, 16 admitted pending requests, 50 max results, 32 cache entries/4 MiB serialized cache and 4 MiB SQLite cache; no upstream requests. This single-process fixture-auth check excludes concurrent deployed load and Chrome.

## Release handoff

Commit the `offer-search-4` writer and reader in one revision. The controller then deploys that revision, runs `.venv/bin/python scripts/rebuild_tour_search.py --catalog var/travel-catalog/catalog.sqlite3`, confirms both agency states `ready`, checks `/api/tours/v2/meta`, `/api/tours/v2/places?q=تهران` and a representative detail with quote inputs, and only then enables the existing v2 flag. The shared catalog was explicitly checked at `offer-search-3`. No shared-catalog rebuild, service restart, deploy or push occurred in this change.

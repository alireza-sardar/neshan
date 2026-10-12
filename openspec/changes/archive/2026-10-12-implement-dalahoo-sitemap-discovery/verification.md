# Verification — 2026-10-12

## Delivered

Dalahoo now performs real robots/default sitemap discovery during live refresh, traverses all in-scope indexes/URL sets with bounded persisted checkpoints and deduplication, and exposes `discover` without trip-detail/catalog collection. The combined detail frontier includes sitemap-only trip IDs, prioritizes primary-list candidates and streams bounded batches. Map URL/checksum/time and indexed candidate URL persist in raw and normalized source observations; normalizer v6 triggers appropriate reprocessing. Primary-list qualification, pricing, exact route ownership, shared BaseTravelCrawler/registry and no-live-quote semantics are preserved. Schema additions do not overwrite raw captures or positive listing membership.

## Source and live checks

- Initial `.venv/bin/python scripts/audit_dalahoo_source.py --mode browser --url https://dalahoo.com/robots.txt --url https://dalahoo.com/sitemap.xml --url https://dalahoo.com/sitemap_tour.xml --output var/health/dalahoo-sitemap-cdp`: 3 operator-CDP navigations, robots allows all and has no Sitemap declaration, default index exposes six children. Tabs/profile preserved.
- Full independent comparison via the same script, `--mode browser` with seven `--url` values: default index, sitemap_blog.xml, sitemap_static_daily.xml, sitemap_static_weekly.xml, sitemap_static_yearly.xml, sitemap_destination.xml and sitemap_tour.xml. Output `var/health/dalahoo-sitemap-full-cdp`. **All seven complete loc URL sets exactly matched HTTP/persisted discovery.** Safe XML projections and dated hashes retained in `tests/fixtures/dalahoo/sitemap-cdp.json`, `sitemap-index.xml`, `sitemap-tour.xml`. XML projections contain public loc values, not original full responses.
- `.venv/bin/python -m travel_crawlers dalahoo discover --db var/health/dalahoo-sitemap-final/archive.sqlite3 --max-requests 30 --seconds 120`: complete, 7 maps (1 index/6 children), 3,670 leaf URL records, 3,669 unique URLs, 800 sitemap trip IDs. Primary listings have 139 distinct IDs, **zero overlap**, yielding **939 combined candidates**. The sitemap's highest trip ID is 32968 and it omits current listed executions. These counts are discovery, not qualified tour or collected-detail counts. Log `var/health/dalahoo-sitemap-final-discover.log`.
- Same discover command using isolated `var/health/dalahoo-sitemap-resume/archive.sqlite3`, first `--max-requests 6 --seconds 90`, then `--max-requests 30 --seconds 120`: first exits 2 with partial coverage (2 maps complete, 1 unresolved failed budget check, 4 pending); resume exits 0 with 7 complete. **Only five unfinished map documents were fetched on resume**, plus three primary listings and robots (9 requests). Successful index/blog maps were not refetched. Logs `dalahoo-sitemap-cutoff.log`, `dalahoo-sitemap-resumed.log` under var/health.
- Warm repeat of discovery reused all seven maps and made only 3 primary-list requests. `--force-refresh` new inventories/cache expiry/three-generation retention are covered in tests. Robots alternate-root fallback and gzip are fixture-tested; this real site has a working default and no declared/gzip roots, so no live fallback/gzip claim.
- `.venv/bin/python -m travel_crawlers dalahoo crawl --db var/health/dalahoo-sitemap-final/archive.sqlite3 --catalog var/health/dalahoo-sitemap-final/catalog.sqlite3 --url 'https://dalahoo.com/trip.cfm?id=33374' --url 'https://dalahoo.com/trip.cfm?id=33375' --url 'https://dalahoo.com/trip.cfm?id=33612' --url 'https://dalahoo.com/trip.cfm?id=33675' --url 'https://dalahoo.com/trip.cfm?id=19267' --max-tours 5 --max-requests 30 --seconds 180`: 5 discovered/saved, 0 failures. Four reported tours qualify; indexed 19267 is titled ویزای ایران, has no matching primary listing/future departure, and remains noncurrent with reasons and sitemap provenance. No indexing-to-inventory inference. Archive has 5 complete/934 pending units; this does not replace the earlier separate 68-detail corpus.
- `.venv/bin/python scripts/verify_dalahoo_provider.py --catalog var/health/dalahoo-sitemap-final/catalog.sqlite3 --output var/health/dalahoo-sitemap-detail-cdp.json --skip-listings --id 33374 --id 33375 --id 33612 --id 33675 --id 19267`: 5 independent operator-CDP detail navigations; **all applicable semantic checks passed**, tabs preserved. Sanitized checks retained in `sitemap-details-cdp.json`; no booking submitted or inventory confirmed.
- Offline shared-base normalize of the same isolated archive/catalog, `--max-tours 5`: 5 skipped unchanged, 0 failures, **0 HTTP requests**. Read-only status and inventory summary preserve archive checksum, reporting complete graph/939 candidates and separate collected states.

## Tests

- `.venv/bin/python -m unittest tests.test_dalahoo_sitemap tests.test_dalahoo_provider tests.test_dalahoo_narratives tests.test_dalahoo_source_audit -v`: **48/48 passed**, final 2.348s; log `var/health/dalahoo-sitemap-tests.log`. Covers source XML projections, default/robots fallback, nested roots/cycles/overlap/host aliases, unsafe URLs, gzip/DTD/node/record/map/trip bounds, atomic map rollback, missing/failed maps, robots denial, durable cutoff/resume/cache/generation retention, exhausted admission, reference-cap coverage, normalized/persisted provenance and current gates. New command help is side-effect free through shared dispatch.
- `.venv/bin/python -m unittest discover -s tests -v`: **342 run, 341 passed, 1 skipped**, final 47.726s; log `var/health/dalahoo-sitemap-baseline.log`. Existing opt-in Tahagasht live-CDP test skipped, not counted passed.
- Strict change validation passed; `git diff --check` passed. Normal archive/canonical validation follow completion.

## Resource measurements

Fresh Python processes: CLI monotonic wall time, process CPU time and Linux `/proc/self/status` VmHWM; byte/request counters from the bounded client. Excludes Chrome/Playwright driver and whole-service/idle memory. One active request per client, pool 2, ≥.8s pacing, explicit total budgets and 4MiB decoded response cap. Two independent cutoff/detail verification invocations briefly overlapped; these are per-invocation observations, not a global workload concurrency guarantee.

| Workload | Requests | Decoded bytes | Wall s | CPU s | Peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Three listings + robots + complete 7-map graph | 11 | 1,647,147 | 9.114 | .532 | 73,056 |
| Deliberate traversal cutoff | 6 | 1,472,426 | 5.783 | .417 | 72,744 |
| Resume remaining maps + listing/robots refresh | 9 | 1,143,408 | 7.844 | .456 | 70,416 |
| Warm cached graph + three listings | 3 | 968,602 | 5.937 | .469 | 69,940 |
| Five explicit details + three listing refreshes | 8 | 1,297,252 | 11.277 | .678 | 75,140 |
| Offline unchanged five-bundle normalization | 0 | 0 | .047 | .028 | 58,420 |

Graph limits: 128 maps, 100,000 total loc records, 10,000 sitemap trip IDs; reference cap 10,000 with explicit truncation distinct from successful listing refresh. SQL-backed edges/candidates and batches of 50 prevent a task/full-archive fan-out. At most three map inventories retained; historical raw detail captures remain separate and reusable. Full-map CDP diagnostic itself used 114,892 KiB Python peak, 23.933s wall and 4.255s CPU; this is a development audit, not recurring collection architecture.

## Limitations

Complete **discovered sitemap graph** verified, not every website/detail page or all current inventory. Only five details collected in this implementation verification, four qualifying. Pending historical candidates need subsequent bounded collection/review; they do not alter current publication. This order neither deploys Dalahoo into the app nor changes production databases/services. No push, restart, credentials or private browser identity collected.

## Final synchronization

- `openspec archive implement-dalahoo-sitemap-discovery --yes`: completed normal validated archive, synchronizing one full modified and one added dalahoo-archive requirement.
- `openspec validate --specs --strict --no-interactive`: **27/27 passed**.

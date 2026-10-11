# Verification — Tahagasht package rate context

Observed and completed on 2026-10-11 UTC. Scope is every rate carrying the unbound label on the 205 current Tahagasht products in the saved app catalog at audit time, plus an offline replay of archived detail records. Published prices and availability are source observations, not reserved room/flight inventory.

## Findings and source fidelity

- Before repair: 20 current unbound detail offers / 100 traveler rows / 56 hotel members; 538 unbound category advertisements from 170 source category URLs. Raw entities were version 7 and catalog checkpoints were `tahagasht-1.11`: this was not an old-normalizer checkpoint being overlooked.
- All 20 detail pages were directly observed using Playwright attached to the existing operator Chrome at loopback port 9339, one owned page under `BrowserLane`. Each had one `.pricesBoxes` table and a complete explicitly named `#tourHotels` section headed «هتل‌های محل اقامت», with no alternative price cards. This layout loses ownership when price rows and hotel introductions are flattened independently.
- One pooled anonymous HTTP GET per detail page produced the same hotel/price facts as the rendered source. All 100 stored raw traveler labels, amounts, original text and units matched live source after excluding extraction-added decimal/unit-code fields. No stale detail amount was found.
- All 538 category advertisements matched native package IDs, exact source origins and price labels/display amounts on 170 current source pages. Three category pages were independently compared through CDP, including the observed document/XHR/fetch request paths; all three rendered price sets matched HTTP. These are package advertisements, without their own explicit hotel/room/traveler rate association. Some titles mention hotels; this does not supply an associated traveler table or room basis.
- After repair: 44 archived fixed package pages / 139 hotel members / 220 traveler rows have one complete fixed accommodation association. All 20 affected current packages are among them. Every member name/order and original row label, amount and unit matches its raw entity records; all 538 category money components and original display text match their raw archive membership and catalog source payloads. No current unbound detailed traveler table remains.
- Sixteen historical unbound detail packages remain archived and fail current eligibility: nine lack hotel records; three advertise `OR SIMILAR` hotel replacements; four Russia pages have two unscoped package tables. Their source associations are not guessed. Their stored structure was inspected offline; their live/historical inventory and table-to-hotel mapping were outside the current-offer source audit.

Private diagnostic facts/captures are under `var/health/tahagasht-unbound/`: per-detail JSON, `summary.json`, incremental `categories.jsonl`, `categories-summary.json`, `category-catalog.json`, `catalog.json`, `replay.json`, `after-inventory.json`, `app.json` and UI screenshots. They contain public source facts, not cookies, authorization headers or deployment credentials. Two sanitized representative source fixtures are committed under `tests/fixtures/tahagasht/`.

## Implementation and replay

- Entity version 8 captures package scope, group ordinal and expected complete member cardinality in both Python/offline and browser compatibility paths. The normalizer `tahagasht-1.12` creates one fixed accommodation, keeps unknown individual facts unknown, and rejects missing/alternative/ambiguous sections. Existing card combinations and advertisements retain their contracts.
- Python/browser extraction parity passed on all 20 captured detail pages. One Google Maps link differed only in percent-encoding of a query colon; parity compares decoded URL semantics and all hotel names, descriptions, group metadata, images, rate values and units. No hotel/rate discrepancy remains.
- All 312 saved tour detail pages now have extraction version 8. Replay streamed one saved page at a time without new source requests. The first diagnostic replay hit SQLite writer contention while the existing scheduled category refresh was running. It had completed 53 pages; the corrected diagnostic closed its read cursor before writing and resumed the remaining 259. Neither the timer nor operator browser was stopped. Stored source history was preserved.
- Shared `BaseTravelCrawler.crawl` normalized all 472 Tahagasht references with one worker: 472 saved, zero failed. A scoped forced replay of 44 fixed groups persisted the final provenance explanation (44 saved, zero failed). Original source observation times were retained; offline normalization did not grant renewed availability.
- App headings distinguish category advertisements through the existing public category provenance text and absent traveler rows. Internal quality flags remain excluded from the public API.

## Checks and actual results

Final focused command:

```sh
.venv/bin/python -m unittest tests.test_tahagasht_fixed_hotels tests.test_tahagasht_hotel_groups tests.test_tahagasht tests.test_tahagasht_card_prices tests.test_tahagasht_availability tests.test_travel_crawlers tests.test_travel_catalog tests.test_telegram_tours -q
```

81 tests ran successfully, with one existing opt-in attached-CDP fixture test skipped because `TAHAGASHT_TEST_CDP` was unset. Required actual source observation and parser parity were performed separately as described above. Six new regressions cover fixed four-hotel/single-hotel scope, mixed/unknown money, multiple tables, alternative suggestions, incomplete raw membership and missing headings. Earlier exploratory test commands named nonexistent test modules; the final command uses the actual repository modules. An ineffective alternative fixture mutation was corrected before acceptance.

- Raw/catalog fixed-group fidelity: 44 pages, 139 members, 220 rows; every source name/order and original label/amount/unit equal.
- Category raw/catalog fidelity: 538 advertisements and their money conversions/original text equal.
- Catalog integrity: 472 bundles, SQLite `ok`, zero foreign-key violations, invalid bundles, projection/checksum/history/search-index errors.
- Authenticated public HTTPS app acceptance: all 20 affected detail API pages return the correct complete hotel group and five traveler rows. Rendered Greece (one hotel) and round-China (four hotels) pages identify their hotels and label advertisements separately, with no obsolete unbound-detail heading. Widths 320, 390 and 1280 have no document/dialog horizontal overflow; no page JavaScript errors. Screenshots were visually inspected. The operator tabs were preserved and only audit-owned resources closed.
- `neshan-telegram.service` is active. Catalog/WAL invalidation and static file serving expose the repair without a service restart; no credentials were read into reports or output.
- `git diff --check` passed. Strict change validation passed. Normal `openspec archive fix-tahagasht-package-rate-context --yes` synchronized all three complete requirement deltas; strict canonical validation passed all 26 specs. The final closure checkbox remained pending until archive/canonical validation actually ran, then was marked complete in the preserved archive. The archive warning concerned that closure step only; no implementation or required source check was skipped.

## Resource measurements and bounds

| Workload | Source requests | Concurrency | Wall / process CPU | Process VmHWM |
| --- | --- | --- | --- | --- |
| 20 detail HTTP + CDP observations | 20 HTTP GETs plus 20 owned-page navigations | 1 HTTP / 1 page | 43.53 s / 1.88 s | 74,056 KiB |
| Category audit | 173 HTTP requests including redirects across 170 URLs, plus 3 owned-page navigations | 1 HTTP / 1 page | Initial attempt timings not retained; final three-URL resume 3.62 s / 0.18 s | Resume 99,892 KiB |
| Remaining offline extraction after writer contention | 0 | 1 page at a time | 13.85 s / 12.76 s | 115,196 KiB |
| 472-reference normalization | 0 | 1 worker | 64.29 s / 61.11 s | 135,392 KiB |
| Final 44-group provenance replay | 0 | 1 worker | 8.05 s / 7.71 s | 57,216 KiB |

Direct HTTP uses existing pooled connections, 0.8-second pacing, streamed 8 MB response cap, 60-second request / 15-second connect timeout and zero automatic retries in the audit. The first category audit reached its 170-request budget after redirects, persisted 167 source-page results, and resumed only the last three pages. No completed source pages were rescanned. Detail responses totalled 4,631,563 bytes; the last three category pages totalled 1,085,983 bytes. Total initial category bytes/timings were not retained after the budget exception and are not claimed. VmHWM is Linux `/proc/self/status` for each diagnostic Python process; shared Chrome, production service and concurrent scheduled refresh memory/CPU are excluded. These measured workloads are not universal memory limits or exhaustive website/booking inventory coverage.

## OpenSpec

All dependent implementation followed proposal, design, full retained requirement deltas and numbered tasks. Canonical changes extend archive/normalization fixed package scope and category display wording while preserving availability, location, money/calendar and browser contracts. Unrelated Hipersia changes were left untouched.

## Audited current detail URLs

- [greece-athenindividual](https://www.tahagasht.com/tours/item/greece-athenindividual)
- [japan-tokyo-4nights-individual](https://www.tahagasht.com/tours/item/japan-tokyo-4nights-individual)
- [parisindividual](https://www.tahagasht.com/tours/item/parisindividual)
- [spain-barcelona-4nights-individual](https://www.tahagasht.com/tours/item/spain-barcelona-4nights-individual)
- [china-tour-10mehr2026-5star](https://www.tahagasht.com/tours/item/china-tour-10mehr2026-5star)
- [china-tour-dec2026-7-5starst](https://www.tahagasht.com/tours/item/china-tour-dec2026-7-5starst)
- [china-tour-nov2026-7-5starst](https://www.tahagasht.com/tours/item/china-tour-nov2026-7-5starst)
- [spain-barcelonmadrid-8nights-individual](https://www.tahagasht.com/tours/item/spain-barcelonmadrid-8nights-individual)
- [paris-barcelona-8nights-individual](https://www.tahagasht.com/tours/item/paris-barcelona-8nights-individual)
- [china-tour-09azar-1405-5starstop](https://www.tahagasht.com/tours/item/china-tour-09azar-1405-5starstop)
- [china-tour-11aban-1405-5starstop](https://www.tahagasht.com/tours/item/china-tour-11aban-1405-5starstop)
- [china-tour-dec2026-9n-5starst](https://www.tahagasht.com/tours/item/china-tour-dec2026-9n-5starst)
- [china-tour-nov2026-9n-5starst](https://www.tahagasht.com/tours/item/china-tour-nov2026-9n-5starst)
- [vietnam-9nights10days-15azar-405](https://www.tahagasht.com/tours/item/vietnam-9nights10days-15azar-405)
- [vietnam-9nights10days-17aban-405](https://www.tahagasht.com/tours/item/vietnam-9nights10days-17aban-405)
- [vietnam-9nights10days-1azar-405](https://www.tahagasht.com/tours/item/vietnam-9nights10days-1azar-405)
- [vietnam-9nights10days-3aban-405](https://www.tahagasht.com/tours/item/vietnam-9nights10days-3aban-405)
- [china-tour-10aban-2026-5starstop](https://www.tahagasht.com/tours/item/china-tour-10aban-2026-5starstop)
- [vietnam-12nights13days-10azar-1405](https://www.tahagasht.com/tours/item/vietnam-12nights13days-10azar-1405)
- [vietnam-12nights13days-12aban-1405](https://www.tahagasht.com/tours/item/vietnam-12nights13days-12aban-1405)

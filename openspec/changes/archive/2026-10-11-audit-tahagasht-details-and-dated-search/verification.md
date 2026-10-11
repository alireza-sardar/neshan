# Verification — 11 October 2026

## Scope completed

- All 340 discovered canonical individual URLs visited using the existing CDP browser: 296 actual detail pages, one category redirect, 43 HTTP 404. All 296 catalog detail URLs are included; no unresolved request remains. PDF/query variants excluded.
- Three distinct dated category templates: hotel-specific THR–IST, domestic THR–KIH, expected-airline W5 THR–SYZ. Dates 2026-10-13 through 2026-10-16, two adults, one room, Economy. Native calendar observed in earlier trace; final explicit DOM inputs validated against transmitted requests.
- Combined search and room expansion captured for each template. Fresh HTTP clients without cookies/authentication replayed all six calls. Nested empty room results retained rather than treated as usable inventory. No reservation/payment action.
- Version-6 currency/program extraction applied to 312 existing tour-root captures. 133 products reprojected with version tahagasht-1.10 and checkpoints. 12 changed pages refreshed; five price-text changes and nine hotel/program/link changes, overlapping on two pages.
- 3,095 price rows retained; hotel entities corrected from 1,268 to 724; 544 program entries stored on 55 pages; 146 flight tabs retained. Independent DOM classification found no unclassified shared content blocks or count mismatches across 312 captures. Source detail and price text matched all 296 audited actual pages after repair.

## Commands and results

```text
.venv/bin/python -m unittest tests.test_tahagasht_card_prices tests.test_travel_catalog tests.test_telegram_tours -q
40 tests passed

.venv/bin/python scripts/check_telegram_tahagasht_program_ui.py
Passed: actual current Vietnam projection, 5 hotels / 13 ordered program entries,
320/390/1280px RTL without overflow, original source order/text, no console errors,
no Maps quota used. Screenshot inspected.

openspec validate audit-tahagasht-details-and-dated-search --type change --strict --no-interactive
Passed
```

Read-only source inspection helpers: `scripts/audit_tahagasht_details.py` and `scripts/audit_tahagasht_dated_flow.py`. One-time writer-isolated repair and independent DOM/source-text comparison results are in `var/health/tahagasht-all-details/repair.json` and `dom-classification.json`. Source inventory/journal, attempt/final dated traces and UI result are in the same private evidence directory. Report: `docs/TAHAGASHT_DETAIL_AND_QUOTE_AUDIT.md`.

The first repair verification checksum used SQLite row object representations, causing a false assertion after fresh captures/extraction. It was corrected to tuple values; the offline pass was resumed and affected catalog projections completed. The ledger identifies initial and resumed counts. Original archived HTML blobs were retained. The refresh writer bypassed frontier reset/enqueue; resumed frontier checksum verification passed. Operator-owned tabs were preserved and owned contexts/pages closed.

## Resource and privacy boundaries

Sequential page visits and paced requests, streamed one-page HTML processing, compact persisted observations, no whole-catalog bundle loading. Final successful search trace: six browser API calls plus six fresh-client replays. Largest sampled combined/room responses ~1.38 MB/~248 KB. Python audit RSS snapshots ~63–95 MB; dated driver ~183 MB. Repair Python snapshot ~87 MB and 41% CPU during normalization. These are samples, not peaks; shared Chrome and production cache memory were not isolated. Inherited `ru_maxrss` is not an incremental-memory measurement. Old attempt failures remain evidence, resolved in the final trace. Cookies, headers, booking material and opaque hotel/result contexts are not persisted. No service was restarted.

## Preserved contracts and limitations

The crawler-audits delta reapplies the unchanged evidence-limitations requirement for installed OpenSpec 1.4.1. Published rates, derived dates and source-listed offers are not confirmed date-selected inventory. Eligibility/location matching and existing ordered RTL rendering contracts are retained. Dated quotes are investigated but not integrated: provider `live_quote_coverage` remains `unsupported`. The successful date pair is not a global availability guarantee. Separate group/async endpoints were inspected in public components/constants but not tested for every template. No cancellation or completed-booking guarantee is asserted.

Normal validated archive synchronizes the currency/program additions and ordered-itinerary requirement. Canonical strict validation is recorded after archive.

## Archive completion

Normal archive synchronized three additions and the unchanged preservation requirement on 2026-10-11. `openspec validate --specs --strict --no-interactive`: **25 passed, 0 failed**. Retained sample/request opaque-field redaction scan and synthetic over-limit HTTP stream check passed. Changed Python modules/scripts compiled successfully; archive/catalog foreign-key checks passed.

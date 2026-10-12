# Unified Tours v2 verification

## Delivered scope

Backend only: Tahagasht and Dalahoo unified at offer level. Agency is a filter; Hipersia is excluded. The additive projection was backfilled into the real local catalog. Subsequent normalized saves update a product's projection atomically. Existing raw archives, normalized bundle meanings, v1 routes and quote contract are preserved. No frontend edit, push, deployment, service restart or substitute Chrome profile.

Planning artifacts were created through installed OpenSpec status/instructions dependencies before implementation. Five existing capabilities have deltas; modified legacy requirements retain their scenarios and are explicitly scoped to v1. Normal CLI archive synchronizes the deltas; canonical validation follows.

## Requirements and evidence limits

| Requirement | Delivery | Evidence or remaining data limitation |
|---|---|---|
| N1 origin city / meeting point | Partial data coverage; contract implemented | Tahagasht 852/852 cities. Dalahoo 51/114 cities, 114/114 verbatim meeting points. Exact full Argentine Square address maps to Tehran from trip 33426's explicit prefix; other addresses/airports do not default to Tehran. |
| N2 canonical places | Partial reviewed gazetteer coverage | Tahagasht 903/978 stop occurrences resolve (92.3%); Dalahoo 63/662 (9.5%). Unresolved nature stops remain named and ordered. Remaining coverage requires geographic disambiguation/review, not an invented country or a claim that source tours are unavailable. |
| N3 duration | Done with unknown counts explicit | Tahagasht explicit nights/days on 425/852 offers; flexible/unknown source timing retained. Dalahoo counts on 114/114; explicit half-day/one-day zero-night programs occupy one calendar day with original label retained. No days-minus-one conversion. |
| N4 date kind | Done | Fixed/window retained, user_selected -> on_request, ISO/Jalali parts supplied; missing timing stays null. On-request range behavior tested with strict/relaxed modes. |
| N5 comparable price | Done with explicit incompleteness | Tahagasht 294/852 and Dalahoo 112/114 have comparable published IRR base adult/person rates. Two Dalahoo mixed-currency offers are excluded from IRR comparison. Base rates are not complete payable totals; indicative airfare/extras remain separate. No FX conversion. |
| N6 trip kind | Done with fallback | Tahagasht 852 package offers. Dalahoo 68 day_trip, 45 group_tour, one other with insufficient supervised-program evidence. Optional transport claims do not establish mandatory modes. |
| N7 availability | Partial source coverage; contract implemented | Dalahoo source observations checked on 114/114. Tahagasht inventory status/time remain unknown (0/852 checked); listing freshness is separate and never relabelled inventory. |
| N8 capabilities | Done | Both providers expose partial/exact/unsupported filter levels and live_quote boolean. Per-offer Tahagasht quote support also requires evidenced configuration and available quote backend. Dalahoo quote unsupported. |

All four v2 endpoints delivered: meta, places, search, detail. Existing quote route unchanged. Unknowns, contradictions, strict mode, origin ownership/fallback, independent agency failures, contextual facets and version changes are tested. Detail retains current same-origin alternatives, evaluated match facts, matches_filters and all applicable current departures. No endpoint fetches upstream source data. Search/meta/places do not deserialize whole bundles; detail reads only its product.

## Operator CDP source observations

Safe dated facts and request paths are in [source-evidence.json](source-evidence.json), in capture order:

1. Dalahoo 33426, 12:42:20 UTC: explicit Tehran/Karaj boarding locations and different departure times; bus, 23 Mehr 1405, 2.7 million toman per-person registration and enabled booking controls.
2. Dalahoo 33375, 12:42:21: Imam Khomeini airport origin, eight-day Turkey departure, international room-category dollar prices plus indicative airfare. Double/single/extra-bed ownership retained; airport alone does not establish city.
3. Tahagasht Europe category, 12:42:29: five published cards, exact THR/IR source metadata, ordered Barcelona/Madrid nights, EUR rates plus unpriced flight and native upcoming control.
4. Dalahoo 33417, 12:59:29: one-day limited departure, bus, supervised services, included meals and separate optional boat cost.
5. Tahagasht domestic category, 13:06:24: online flight+hotel controls for Kish/Qeshm/Mashhad, exact origin/destination codes, tour-package-search=1. Observed GET document/config/calendar paths only; no quote POST or inventory claim.
6. Tahagasht Vietnam detail, 13:28:38: incorrect li selector captured no facts. This probe is retained as failed evidence, not claimed as success.
7. Same Vietnam detail, 13:29:31: visible p/div/li/td/span probe captured included hotel stays, guaranteed flight and bus transfers, with tourServiceTitle ownership. Parenthesized aircraft-model alternatives do not make the guaranteed flight optional. No hotel-rate association or segment is inferred from these services.

Scope: six distinct public source pages/templates, not an exhaustive crawl or live inventory sweep. The shared BrowserLane was briefly busy before the Vietnam check; subsequent bounded observation completed. Attached to the existing loopback 9339 Chrome, used only owned anonymous contexts, allowlisted GET navigation/request routes, retained no cookies/auth headers/operator URLs, closed owned contexts and preserved operator tabs. No Chrome restart. Public semantic captures omit raw source payloads and private diagnostic data. Fixtures complement these observations; they do not replace them.

## Test commands and actual results

```bash
.venv/bin/python -m unittest tests.test_unified_tours_v2 tests.test_telegram_tours tests.test_travel_catalog -v
.venv/bin/python -m unittest discover -s tests -v
```

- Final focused run: **61 passed**, 2.689 seconds.
- Final baseline: **384 ran**, **383 passed / one skipped**, 52.642 seconds. Existing test_tahagasht.DOMTests.test_actual_browser_parser requires TAHAGASHT_TEST_CDP; it was skipped, not passed. Independent scoped operator CDP observations above did complete.
- Contract checks cover all endpoints, authentication/CSRF, invalid requests/404/409, strict/relaxed unknowns and contradictions, same-offer ownership, exact aliases and reviewed address mapping, legacy v1, decimal comparisons/non-IRR/mixed base rates, Jalali dates, on-request/windows, dynamic expiry, paging/version/request binding, contextual facets, agency failure isolation, no bundle loads during search, admission and atomic projection rollback.
- Source regressions include Dalahoo 33426, 33375 and 33672 source fixtures, hotel/rate ownership, zero base plus unpriced required costs, supervised programs and optional/alternative Tahagasht services.
- git diff --check passed. openspec validate unified-offer-search-v2 --type change --strict --no-interactive passed. openspec archive unified-offer-search-v2 --yes completed normal synchronization: five added requirements and four modified requirements across five existing capabilities. openspec validate --specs --strict --no-interactive passed **27/27** canonical specs. All tracked tasks complete; archive path is openspec/changes/archive/2026-10-12-unified-offer-search-v2/.

## Real saved catalog and resources

Offline index command (GNU time, retained in rebuild-resource.txt):

```bash
/usr/bin/time -f 'wall_seconds=%e cpu_user_seconds=%U cpu_system_seconds=%S peak_rss_kib=%M' \
  -o openspec/changes/unified-offer-search-v2/rebuild-resource.txt \
  .venv/bin/python scripts/rebuild_tour_search.py
.venv/bin/python scripts/benchmark_tour_search.py --samples 120 \
  --output openspec/changes/unified-offer-search-v2/benchmark.json
```

Rebuild: **1,381 products** (472 Tahagasht + 909 Dalahoo), **2,402 indexed offers**, both agency projections ready; **7.76 seconds wall**, **5.20 user + 2.26 system seconds CPU**, **98,896 KiB peak RSS**. One bundle retained at a time, agency-independent commits, no upstream requests. Historical rows remain indexed but ineligible for publication.

Benchmark capture **2026-10-12T13:37:31.496343+00:00**: **205 Tahagasht tours / 852 current offers**, **110 Dalahoo tours / 114 current offers**. Counts are capture-time eligibility, not exhaustive new crawling or a future inventory guarantee.

HTTP search (120 samples): p50 **14.059 ms**, p95 **29.932 ms**, max **36.543 ms**. HTTP meta (120 samples): p50 **4.398 ms**, p95 **6.506 ms**, max **10.984 ms**. Nine distinct cold search shapes: p95 **83.268 ms**, max **136.047 ms**; cold meta **33.313 ms**. Both requested latency targets met for this workload. These are local in-process aiohttp TestClient endpoint calls with fixture authentication/disposable state against the real catalog, not deployed network or concurrent-load measurements.

Measured benchmark wall **3.095 seconds**, process CPU **3.056 seconds**, Linux /proc VmHWM and VmRSS **82,640 KiB** (~80.7 MiB). Excludes Chrome/deployed-service resource use and startup imports from elapsed/CPU interval. Bounds: one active SQLite worker, 16 admitted requests, two-second SQL deadline, page max 50, cache max 32 entries / 4 MiB serialized contents, SQLite connection cache 4 MiB. Python object overhead/process baseline are additional; these are not hard total-process RAM caps. Bounded idle cache/gazetteer retention remains. No production identity or source network request in benchmark.

Full metrics, coverage and sanitized example request/response are in [benchmark.json](benchmark.json). Example is strict Dalahoo + place:thr + day_trip, limit=1. Responses carry decimal strings, ISO/Jalali fields, canonical city plus meeting point, source URL, match explanation and catalog_version; no HTML or source cookies.

## Remaining rollout/data limits

Frontend switch and deployment belong to the controller; none performed. Geographic review/alias expansion is still needed for the unresolved stops and addresses. Source-absent exact hotel stars, meal plans, dates and Tahagasht inventory remain unknown. There is no inferred payable full price or Dalahoo live quotation. Freshness expiration continues automatically; routine provider refresh must maintain listing evidence. No required implementation or source-observation check remains pending for this scoped backend contract.

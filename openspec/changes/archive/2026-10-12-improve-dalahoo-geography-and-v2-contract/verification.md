# Verification: Dalahoo geography and Tours v2 contract

## Delivery
Implemented reviewed exact geography/provenance, separate source visited regions, explicit ambiguity, contextual zero-count and availability facets, safe owned quote inputs, opt-in backend/bootstrap gate, failed-incompatible-agency isolation, and actual contract/lifecycle docs. V1, quote semantics/prices, source current eligibility, stop order and transport collection are preserved. No frontend/worktree edits, push, deployment, service restart, credential reads or private user/job inspection.

## Coverage and human review
At fixed comparison time 2026-10-12T13:59:33.593118Z, 113 Dalahoo offers were current (109 products). The earlier controller's 114-offer cohort had one execution whose published start had elapsed; its three resolved stops explain 63/662 becoming 60/659 in this comparison.

| Fact | Before | After |
|---|---:|---:|
| Origin city | 51/113 | 87/113 (77.0%) |
| Ordered stop resolutions | 60/659 (9.10%) | 393/659 (59.64%) |
| Explicit source visited region/country | not projected | 113/113 |
| Changed source stop order | — | 0 |

There are 135 newly resolved unique names/addresses. [Thirty varied review rows](geography-review.md), [full safe sample/coverage](geography-coverage.json), [comparison baseline](coverage-before.json). All 31 Iranian provinces have source Persian labels and retained ids. Natural Earth provenance/revision and Dalahoo capture hashes/ownership/scopes are in the reviewed gazetteer. No fuzzy matching; no missing origin default to Tehran. The 26 remaining origin cities and 266 stop occurrences are not fabricated. Reviewed identities remain source-scoped where needed. Karaj's obsolete Natural Earth parent is deliberately not adopted. Tahagasht retains 852 current offers/205 products, 852 resolved origins and 903/978 resolved stop occurrences.

## Commands and results
- `.venv/bin/python -m unittest tests.test_tours_v2_followup tests.test_unified_tours_v2 tests.test_telegram_tours tests.test_travel_catalog -v`: **71 passed**, 1.972 s. Includes geography context/ambiguity, whole compound province versus multi-region field, owned quote-origin/constraints, availability/zero choices, versioned rebuild failure isolation, flag default/env/auth/CSRF and v1.
- `.venv/bin/python -m unittest discover -s tests -v`: **394 run; 393 passed, 1 skipped**, 48.231 s. Skip: existing opt-in Tahagasht attached-browser parser check (`TAHAGASHT_TEST_CDP`); it is not reported as a live pass. Scoped Dalahoo CDP observations below are separate.
- `/usr/bin/time -v .venv/bin/python scripts/rebuild_tour_search.py --catalog var/travel-catalog/catalog.sqlite3`: **1381 products, 2402 indexed offers**, both agency states ready, exit 0. Last pass: **9.25 s wall, 5.75 s user + 3.21 s system CPU, peak RSS 98632 KiB (~96.3 MiB)**. [Exact last resource output](rebuild-resource.txt). Streams existing validated bundles; zero upstream requests. Last pass also refreshes added transit-capture provenance.
- `.venv/bin/python scripts/audit_tour_geography.py --baseline openspec/changes/improve-dalahoo-geography-and-v2-contract/coverage-before.json --output openspec/changes/improve-dalahoo-geography-and-v2-contract/geography-coverage.json`: results in table; bounded sample option separately checked with one returned row. Archive paths now replace the active change path for replay.
- `.venv/bin/python scripts/benchmark_tour_search.py --samples 120 --output openspec/changes/improve-dalahoo-geography-and-v2-contract/benchmark.json`: actual local HTTP/TestClient with fixture authentication and real saved catalog, 120 search/meta samples and nine cold shapes. **Search p95 45.443 ms; meta p95 8.447 ms; cold meta 61.117 ms; cold search p95 117.200 ms (max 190.584 ms)**. **Peak process RSS 97164 KiB (~94.9 MiB), process CPU 4.040 s, wall 4.231 s**, zero upstream requests. One worker, admission 16, 2-second SQL deadline, max page 50, 32-entry/4-MiB serialized cache and 4-MiB SQLite cache remain. This is not a concurrent/deployed load or Chrome memory measurement.
- `git diff --check`: passed.
- `openspec validate improve-dalahoo-geography-and-v2-contract --type change --strict --no-interactive`: passed before archive. `openspec archive improve-dalahoo-geography-and-v2-contract --yes`: completed normally, synchronized all three modified requirements and retained artifacts. `openspec validate --specs --strict --no-interactive`: **27 passed, 0 failed**. `openspec list`: no active changes.

## Live observation scope
Existing operator Chrome attached over loopback 9339; read-only anonymous owned context, one page, GET-only navigation guard with zero-follow redirects, 30-second timeout and 4-MiB document cap, at least 0.8-second pacing. Operator-owned tabs remained open and owned contexts were closed. No substitute profile, booking/account requests, cookie/header reads or raw form values.

**35 primary document attempts across 32 distinct public URLs**: initial three details; 31-document loop (28 trip details plus two related geography articles and contact page); one independent transit-geography article. **34 navigations succeeded; article news id 1250 failed (Error)** and is not source proof. Dated public facts/DOM selectors/hashes: [initial capture](source-geography-cdp.json), [representative details](geography-evidence.json), [independent transit claim](transit-geography-cdp.json). The 31-document loop took 160.073 s with 3.504 s process CPU; Chrome peak RSS and subresource request totals were not measured. This does not claim exhaustive source coverage. Published geography was present in retained DOM glance/day programs; no new API or browser fallback is required for recurring collection.

Interpretation examples: exact province fields, owned Tehran departure prose, complete-address ownership, distinct target versus transit parents, Tehran city walks and named local natural sites. Dalahoo's article places Firuzkuh in Tehran independently of a Mazandaran trip target; Nain's related article establishes Isfahan. Only selected public editorial geography is retained; unrelated broad paragraph capture was removed before evidence publication.

## Frontend contract and rollout
[UNIFIED_TOURS_SEARCH.md](../../../../docs/UNIFIED_TOURS_SEARCH.md) covers all six requested contract questions, plus rebuild lifecycle. [Actual response excerpts](contract-examples.json) include places envelope, two Dalahoo owned boarding offers, real safe Tahagasht quote controls, zero-count/availability facets. Actual agency warnings were empty; the stale example is generated from the real catalog with a deliberately advanced test clock and clearly marked, while unavailable behavior is covered by isolated failed-agency tests. No unhealthy production incident is claimed.

Flag `TELEGRAM_TOURS_V2_ENABLED` defaults false; authenticated v2 returns `tours_v2_disabled` 503 until opt-in, `/api/me.features.tours_v2_enabled` tells the frontend which contract to choose. Explicit offline backfill after projection/gazetteer revisions; automatic affected-product refresh after `TourCatalog.save_bundle`. Incompatible global projection returns 503, failed incompatible agency rows are suppressed with a warning while healthy agencies remain available, compatible prior rows expire normally. Quote form uses source-owned Location objects and user dates/party; published offer/hotel ids are never mistaken for live inventory choices.

## Remaining scope
Intentional geography gaps require more source-specific curation. Frontend integration and controller-owned rollout/enablement are pending outside this backend order. No required backend implementation/live source check remains pending. This report makes no deployment-health or inventory guarantee.

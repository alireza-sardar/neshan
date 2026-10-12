# Verification — registry-driven unified Tours

## Delivered behavior

`AgencySpec` now owns `name_fa`, `tours_enabled`, `search_adapter` and `display_order`; `registry.tours_agencies()` is the lightweight enabled directory. Projection refresh, v2 agency validation, enabled-only query/facets, meta, warnings, checkpoint/freshness versioning, display names, offline rebuild status and benchmark coverage use it. Disabled rows remain stored. Unknown/disabled agency IDs return HTTP 422. `offer-search-4` and stored fact shape are unchanged.

The test-only `fixture_agency` was registered solely with `patch.dict(registry.AGENCIES, ...)` and a test-owned `search_facts.py`. Its current offer appeared in meta, facets and filtered search; no rows gave `unavailable`, an indexed but unqualified offer gave `empty`, a failed adapter rebuild warned without removing Tahagasht/Dalahoo, and disabling hid its indexed row while the row remained stored. A subprocess registry import loaded neither `sqlite3` nor Playwright.

## Regression and resource checks

- `.venv/bin/python -m unittest tests.test_registry_driven_tours tests.test_unified_tours_v2 tests.test_tours_v2_contract_gaps tests.test_tours_v2_place_options -q`: 41 passed.
- Full isolated baseline: `.venv/bin/python -m unittest discover -s tests -v`: 417 tests, OK, one skipped. The optional attached-CDP Tahagasht DOM test is skipped when `TAHAGASHT_TEST_CDP` is unset; this change does not modify source crawling or UI.
- Prior committed `c97eb5d` reader and new reader ran against the **same shared catalog read-only**, fixed clock `1791825600`, meta plus five searches (all, each agency, exact Tehran, price sort). Canonical JSON SHA-256 was identical: `7ff016bef30deb42206b85eabdcc97e5bbadbc66fa2799258f883d80af051ac9`. Only the nondeterministic `generated_at` field was removed. Catalog version and cursors were retained in this comparison.
- `openspec/changes/registry-driven-unified-tours/benchmark.json` records the current 120-request HTTP benchmark, 10 cold searches, in-process fixture auth and isolated disposable state. Shared catalog stayed read-only; there were zero upstream requests and one database worker. Current eligible projection: Tahagasht 852 offers / 205 tours, Dalahoo 113 offers / 109 tours.

| Same-catalog benchmark | Previous `c97eb5d` | New reader |
| --- | ---: | ---: |
| Search HTTP p95 | 50.801 ms | 49.219 ms |
| Meta HTTP p95 | 8.637 ms | 8.680 ms |
| Cold meta | 175.155 ms | 171.150 ms |
| Process peak RSS (`/proc/self/status` VmHWM) | 107228 kB | 101640 kB |
| Elapsed / CPU | 6.239 / 6.051 s | 6.253 / 6.110 s |

The same benchmark script/cases were used in a temporary archive of `c97eb5d`; only its agency enumeration line was adapted to the old registry. These are sequential local samples, so small timing differences are measurement noise; both p95 budgets (search <500 ms, meta <200 ms) hold. This is not concurrent/deployed-service performance.

## UI/CDP and limitations

Read-only grep of `telegram_web/assets/unified-tours*.js` found meta-driven agency controls. `unified-tours-core.js:40` still has a Tahagasht-specific image suppression branch; lines 165–166 name Dalahoo in demo warning/stale fixtures. No UI file was changed. This backend/registry refactor does not change a crawler or website interpretation, so no live source CDP observation was performed. No UI screenshot, deployment, service restart or shared-catalog rebuild was performed.

The current quote service and `quote_inputs` remain Tahagasht-specific. Onboarding a new non-quote agency requires only its source-owned modules and registry entry; supporting a second live-quote provider still needs a separate generic quote contract and implementation. This limitation remains explicit in agc-front.

## OpenSpec

`openspec validate registry-driven-unified-tours --type change --strict --no-interactive`: valid. `git diff --check`: clean. `openspec archive registry-driven-unified-tours --yes`: completed and synchronized three modified requirements. `openspec validate --specs --strict --no-interactive`: 27 passed, 0 failed.

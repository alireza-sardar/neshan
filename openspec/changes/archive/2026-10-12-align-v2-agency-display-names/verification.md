# V2 agency metadata consistency

Meta, search and detail now reuse the Persian names طاهاگشت / دالاهو. Stored bundles and v1 are unchanged. Projection compatibility is offer-search-2, requiring explicit offline backfill; the real local catalog was rebuilt successfully. This follow-up corrects display metadata discovered in the preceding change's saved example; its source observations and N1–N8 interpretation remain applicable.

## Actual verification

```bash
.venv/bin/python -m unittest tests.test_unified_tours_v2 tests.test_telegram_tours tests.test_travel_catalog -v
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/rebuild_tour_search.py
.venv/bin/python scripts/benchmark_tour_search.py --samples 120 --output openspec/changes/align-v2-agency-display-names/benchmark.json
openspec validate align-v2-agency-display-names --type change --strict --no-interactive
```

- Focused: **61 passed**, 2.364 seconds. Endpoint assertions cover Persian labels despite bilingual stored agency names.
- Baseline: **384 ran**, **383 passed, one skipped**, 51.016 seconds. Existing opt-in Tahagasht DOM test needs TAHAGASHT_TEST_CDP; skipped is not passed. Required representative CDP checks completed in the preceding source audit; no new source collection or crawler interpretation was introduced here.
- Backfill: **1,381 products / 2,402 offer rows**, both agencies ready. GNU time **9.01 seconds wall**, **5.66 user + 2.48 system CPU seconds**, **98,412 KiB peak RSS**. Saved sources and normalized bundles were not refetched or rewritten.
- Latest benchmark at **2026-10-12T13:44:18.224834+00:00**: **205 Tahagasht tours / 852 current offers**, **110 Dalahoo tours / 114 current offers**. Dynamic expiry/freshness can change these capture-time counts.
- 120 local HTTP search samples: p95 **37.395 ms**; 120 meta samples: p95 **12.193 ms**. Nine cold search shapes: p95 **89.769 ms**, max **129.145 ms**; cold meta **47.295 ms**. Both requested targets met in this workload.
- Benchmark **3.861 seconds wall**, **3.524 process CPU seconds**, /proc VmHWM/RSS **82,420 KiB** (~80.5 MiB). In-process aiohttp HTTP endpoints, fixture auth/disposable state, real saved catalog; excludes Chrome/deployed process and is not a concurrent-load test. Zero upstream requests. Existing one-worker/16-admitted-request, 50-result, two-second SQL and bounded cache limits remain.
- [benchmark.json](benchmark.json) contains the sanitized example request/response with corrected Persian agency label and coverage. All previous source-data gaps remain explicit: Dalahoo origin city 51/114 and resolved stops 63/662; Tahagasht 852/852 cities and 903/978 resolved stops. No full-price, unknown hotel or inventory facts were fabricated.
- git diff --check and strict change validation passed. openspec archive align-v2-agency-display-names --yes completed normal synchronization of the full modified requirement with retained scenarios. openspec validate --specs --strict --no-interactive passed **27/27** canonical specs. All tracked tasks complete.

No frontend edit, deployment, push, service restart or private operator data access. Broader geo review and controller-owned UI rollout remain pending outside this backend scope.

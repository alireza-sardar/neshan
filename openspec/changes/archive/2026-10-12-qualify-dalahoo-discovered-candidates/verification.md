# Verification — candidate examination

Status: all 939 discovered candidates examined and reconciled; required implementation, source checks and tests complete.

## Scope and source readings

Existing operator Chrome on loopback CDP 9339 was preserved. Read-only attached
checks used owned anonymous contexts, scoped guards, public DOM/network facts and
no booking submissions. All reported completed checks preserved operator tabs.
- Source audit: three navigations (32968 expired/closed, 19267 visa/service, type-3 listing), 19.652s wall, .753s Python CPU, VmHWM65,148KiB. Measurement excludes Chrome/driver.
- Ten representative normalized comparisons: nine passed; the original checker expected a composite boarding origin and failed 33426. The checker now compares both exact source-owned origins and owned departures. Targeted one-page recheck passed; the mismatch was diagnostic, not erased.
- Final persisted comparisons: seven pages 33426,33672,33673,33374,33375,33612,33675 passed. A further two-page foreign check passed every labelled rate row, complete hotel cardinality/names/cities/stars and owned stay nights.
- Targeted observed rows for33586/33482/33681 did not establish missing mode taxonomy; no inferred bus/walking approval was added.17743 returned301 to sanitized public destination18946 without following that destination.
- All 49 new semantic representatives have fixture checksums/source time/hash/program fingerprint and field/owner claims.38 earlier reviewed programs remain retained. Every execution owns its own fare/date/state; optional places, stories and architectural comparisons do not become mandatory route stops.

Private source-only operational captures/logs: `var/health/dalahoo-qualification-*`.
The compact independent CDP manifest is `cdp-evidence.json` (including the original failed boarding comparison and corrected passing recheck). Final safe cohort/acceptance manifests will be retained with this change; no cookies,
auth headers, identity, input/private form values, credentials or job data belong in them.

## Commands/results

Focused command:
`.venv/bin/python -m unittest tests.test_dalahoo_qualification tests.test_dalahoo_provider tests.test_dalahoo_sitemap tests.test_dalahoo_narratives tests.test_dalahoo_source_audit -v`
66 passed in 5.945s. Covers qualification resume, failed retry, crash before catalog
acknowledgement, freshness/version/membership, source-only versus stale, pre-request
budget denial, retired redirects, four-slot overlap/pacing/budget/cleanup, field
ownership, optional/return visits, free/partial prices and event drift/conflicts.

Full required baseline: `.venv/bin/python -m unittest discover -s tests -v`.
Final baseline: 360 tests in 44.233s; 359 passed, one opt-in Tahagasht CDP check skipped. A skipped check is not a live pass.

## Bounded workloads and measured resources

Fresh Python CLI reports `time.monotonic`, `time.process_time`, Linux
`/proc/self/status` VmHWM and client requests/decoded bytes. Chrome, other processes,
and whole-service idle memory are not included. Concurrent independent tests do
not enter a collector's CPU counters; these are scoped observations, not limits.

| Workload | Requests | Decoded bytes | Wall s | Python CPU s | Peak Python KiB | Result |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Initial ordinary one-slot crawl |305|15,074,839|1200.055|14.528|98,592|304 attempted,290 saved,14 failures; an overlapping schema diagnostic caused3 transient DB locks, so not a clean performance comparison |
| First isolated reprocessing |0|0|20.975|13.459|65,140|291 saved,0 failed; missing listing incorrectly marked52 source-only records stale, fixed subsequently |
| Two-slot qualification |295|10,180,098|1200.181|21.737|97,988|262 saved plus terminal redirects;583/939 examined,356 unexamined,2 failures, cutoff; configured2-slot bound, actual peak was not instrumented in that process |
| Updated offline reprocessing |0|0|113.312|96.851|65,812|553 saved,0 failed; stale classification corrected, no pending semantic/stale decisions |
| Four-slot qualification |315|11,450,531|1200.234|26.321|97,216|306 saved;895/939 examined,44 unexamined,7 failures including 4 admitted requests interrupted at deadline; actual peak 4 requests |
| Final 51-page qualification/retry scope |62|3,221,538|199.753|5.035|89,704|50 saved plus 1 retired redirect;all 939 examined,zero due/failures;actual peak 4 |

The final bounded pass selects the 44 unexamined URLs and 7 failed URLs explicitly from the source archive, then uses `qualify --force-refresh --max-tours 0 --max-requests 120 --seconds 600` with those 51 `--url` arguments. Its result is complete below. Different cohorts/source latency mean the two/four-slot measurements are not a controlled speed comparison. Ordinary crawl remains one active
request/pool two. Qualification uses at most four active requests/pool four and a
four-reference awaited batch; all starts retain ≥.8s pacing, body cap 4MiB,
sanitized raw cap 512KiB, requests≤500/runtime≤1200s per invocation,30s request
timeout and bounded redirect depth. Discovery retains128maps/100000locs/10000trip
bounds and SQL batches 50. No recurring browser or per-page LLM call.

Full force-normalization was verification/migration work; routine qualification
reuses fresh captures/decisions and shared checkpoints rather than repeating it.
Archive writers were sequential after diagnosing the initial overlapping write.

## Acceptance and limitations

Approved records persist locally in `var/travel-catalog/catalog.sqlite3`; raw and
qualification evidence are separate in `var/dalahoo/archive.sqlite3`. Noncurrent
facts remain distinguishable. Retired responses receive dated sanitized response
records without fabricated normalized tours. Cohort completion applies to the
latest discovered sitemap graph plus primarytypes1/2/3; it is not all possible
unindexed pages, seat inventory or final mixed-currency quotes. Published offers
require agency confirmation. No deployment, push, service restart or Telegram
agency-selector enablement is included.

## Final cohort/database reconciliation

At 2026-10-12T12:20:12.684852+00:00, the refreshed seven-map graph still contained 800
trip candidates and the three primary lists 139 other IDs:939 combined, no overlap.
All939 are examined:110 approved,729 explicitly rejected,68 source-incomplete,2
source-conflicting,30 retired redirects. No unexamined/due/failed/stale/pending
semantic decisions remain. All 909 valid captured bundles are persisted locally;30
retired responses have separate evidence and no invented normalized tour.

The approved 110 products own 114 choices. Reconciliation validated every persisted
bundle, compared decision/current flags and relational offer/departure/hotel/
accommodation/transport identities, exact offer-departure links and amount/currency/
status price-component projections:zero inconsistencies. Source comparisons above
independently validate representative interpretation and complete hotel/rate groups.

Evidence artifacts: `cohort-summary.json`, `candidate-decisions.jsonl` (one row per
candidate, dated reasons/source hashes and persistence), `approved-tours.json`
(dated exact origins, ordered stops, departures, owned fares, accommodation members
and modes), `cdp-evidence.json`. These are sanitized public agency facts. The source
archive and shared catalog remain ignored local databases; no DB binary is committed.

All seven failed attempts were explicitly retried.29350 resolved as a retired
replacement-trip redirect; the other six returned valid source captures, including
30621's earlier timeout and four requests interrupted at the previous runtime
deadline. No failure was reclassified as success without examination.

## Workflow completion

`openspec validate qualify-dalahoo-discovered-candidates --type change --strict --no-interactive` passed. `openspec archive qualify-dalahoo-discovered-candidates --yes` validated and synchronized one added and one modified Dalahoo requirement, preserving retained scenarios. `openspec validate --specs --strict --no-interactive` passed all 27 canonical specs. All implementation/verification tasks are complete. Commit scope is explicit authored paths only; no push, deployment or restart.

# Verification — 2026-10-11

## Delivered behavior

Hipersia now owns a lazy anonymous aiohttp pool, validates initial/redirect scope,
streams under its body cap, observes bounded GET Retry-After/backoff, and enforces
total attempts/deadline, decoded HTML complexity and independent frontier/worker
limits. Persisted discovery stages commit membership atomically; ordinary resume
reuses completed discovery/details. Cancellation/deadlines join workers, close
clients and leave interrupted work retryable. Parser-version/checksum caches
re-extract saved evidence offline independently of the unchanged normalizer.
Status/verify remain read-only; source facts, ABC/base events, separate archives,
unknown inventory and unsupported exact quotes remain preserved.

## Source and semantic observation

- `PYTHONPATH=. .venv/bin/python -u scripts/audit_hipersia.py --output var/hipersia-lifecycle-acceptance/cdp`: real Playwright attached to the existing known-profile Chrome/CDP on loopback port 9339 through BrowserLane, two lists and eight detail templates. Original operator tabs preserved; only the owned page/listener closed. Public document GETs and homepage GET `/ajax/service` observed. Both lists displayed six cards, native menu selection and no pagination links; preview is not used as an inventory API.
- Anonymous capture matched independent DOM list identities/titles/subtitles, and all eight detail titles, price-row associations and complete authored sections. Whitespace-only layout differences were removed for comparison; foreign/apex/encoded detail URLs were canonicalized through the scoped identity parser. Detail samples: 90907, 109102, 92431, 111689, 119012, 92388, 90944, 90945. China had zero price rows, Brazil two separate rows; currencies/calendar/routes are preserved by existing shared mapping regressions.
- `scripts/audit_hipersia.py --errors-only --output var/hipersia-lifecycle-acceptance/states`: nonexistent numeric detail 999999999 returned HTTP **200**, had no `serviceContent` and was rejected by the parser. Separate anonymous robots/detail HTTP probe also rejected that response (two attempts, no retry of semantic errors).
- Both native lists were nonempty. Empty/drift acceptance explicitly used controlled mutations of the attached native DOM: remove cards and set declared zero within its observed container, then insert a malformed candidate card. Independent DOM had zero cards and parser recognized zero; malformed card was rejected. These are synthetic states, not claims of empty source inventory or live source drift. Fixed fixtures additionally test missing counts, positive count/no cards and ambiguous zero.
- Private sanitized captures/results are under ignored `var/hipersia-lifecycle-acceptance/`, mode 0600. No cookies, authorization headers, deployment secrets or booking contexts were captured. Browser error-only report scope was clarified after the observation; actual state records/counts remain the evidence.

## Resource and resume acceptance

Live collection used isolated diagnostic archives, not customer/default archives.
Each run used two fixed workers, globally paced 0.8-second request starts, 30-second
request timeout, three GET attempts maximum, 2 MiB streamed decoded body cap,
25,000 DOM nodes/100 depth/2 MiB decoded characters, two native filters, 20 pages
and 20 pending page URLs per list, 2,000 selected identities, default 100 total
attempts/300 overall seconds. No assets or booking/quote calls were collected.

| Workload | Requests | Decoded bytes | Saved / failed | Actual HTTP concurrency | Elapsed seconds | Process CPU seconds | VmHWM KiB |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| `hipersia crawl --db .../resume.sqlite3 --max-requests 2` | 2 | 76,254 | 0 / 0 | 1 | 4.266 | 0.036 | 59,332 |
| Resume same archive with defaults | 14 | 1,175,969 | 12 / 0 | 2 | 19.597 | 0.271 | 64,644 |
| Cold separate diagnostic archive | 15 | 1,252,177 | 12 / 0 | 2 | 19.878 | 0.252 | 65,140 |
| Cached resume after cold | 0 | 0 | 0 / 0, 12 skipped | 0 | 0.010 | 0.002 | 65,140 |

The two-attempt run exited 2 with truthful partial/budget status, committed its
recognized first list, and left remaining work pending. Resume fetched the
remaining list and details without refetching the completed list. Completed runs
each created and closed one client; cached resume created/closed zero clients.
Snapshot times were preserved on cache hits. Payload/queue limits are distinct
from measured process RSS: after client closure and two idle seconds the sequence
retained 65,140 KiB (about 63.6 MiB); process CPU during those idle seconds was
0.000193 seconds. Runtime/SQLite/Python allocations remain resident.

Linux `/proc/self/status` VmHWM/VmRSS was used, avoiding inherited tool-runner
`ru_maxrss`. Cutoff was a separate process; resume/cold/idle shared a process, so
their HWM covers that sequence, not independently reset cold-only peaks. Process
CPU excludes shared Chrome and deployed service, as does RSS. These measurements
are one dated, bounded workload, not exhaustive website coverage, universal peak
limits or a promise of zero idle resources.

## Automated and offline verification

- `.venv/bin/python -m unittest tests.test_hipersia_lifecycle tests.test_hipersia tests.test_travel_crawlers tests.test_travel_catalog -v`: **57 passed** on final runtime code. Behavior checks include persisted page resume, request/time cutoff, malformed refresh atomicity, recognized empty commit retaining details, independent frontier cap, foreign redirect rejection before upstream admission, retry/body/robots failure, long throttle pause, cancelled workers/closed client/released writer lock, zero-client idle, bounded DOM, offline parser-version selectivity and extraction corruption.
- `.venv/bin/python -m unittest discover -s tests -v`: **250 run, 249 passed, one skipped**, about 31 seconds. Skip is the unrelated opt-in Tahagasht attached-Chrome test (`TAHAGASHT_TEST_CDP` absent), not a Hipersia check. The final capture/extraction hash metadata refinement was followed by the 57 focused tests. Concurrent unrelated Tahagasht/UI work in the workspace was not edited as part of this change.
- Real legacy archive copied into isolated `legacy-offline.sqlite3`: all **30** original snapshot rows unchanged after additive migration/selective offline extraction (14 referenced captures cached). First shared import saved 12 bundles, repeat import skipped all 12 with zero failures. Archive verification and shared catalog verification passed integrity, foreign keys, source/version hashes, projection consistency and search indexes. Original archive and previous full-data exports remain untouched.
- Command help exposes new budgets without I/O. Existing help/identity/read-only/scope/shared ABC, source calendar/money/route/current-offer and unsupported quote checks passed. `git diff --check` passed.

## Limits and completion

Cached discovery requires explicit refresh to see source changes. Historical/
unlisted captures remain retained; stage failure cannot erase committed evidence.
No new live-quote capability, source inventory guarantee, browser collection
fallback, deployment or service restart is introduced. Pagination resume was
tested with explicit fixture links; current live native lists exposed no paging.
Required Hipersia attached-session, semantic, error, lifecycle, resource and
offline compatibility checks completed. Strict change validation, normal archive
and strict canonical validation completed:

- Strict change validation passed before normal `openspec archive revise-hipersia-resource-lifecycles --yes`.
- Normal archive synchronized the complete modified requirement into `hipersia-archive` and preserved proposal/design/tasks/evidence at `openspec/changes/archive/2026-10-11-revise-hipersia-resource-lifecycles/`.
- The archive's single incomplete-task warning referred to the final archive/canonical-validation task itself; implementation and required acceptance were complete. That task was checked after synchronization and canonical validation actually succeeded.
- `openspec validate --specs --strict --no-interactive`: **26 passed, zero failed**. Capability index now records Hipersia's four requirements/15 scenarios.
- Final focused suite after indexed selective extraction and hash metadata refinements: **57 passed**; final diff whitespace check passed.

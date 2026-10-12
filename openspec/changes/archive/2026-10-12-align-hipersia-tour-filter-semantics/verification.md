# Verification — align-hipersia-tour-filter-semantics

Verified 2026-10-12. This audit repairs Hipersia mapping and reports source limits;
it does not enable the provider in the Mini App or claim complete congruence.
The [matrix](/home/sapo/Desktop/Finabce/other_projects/neshan/docs/HIPERSIA_FILTER_CONGRUENCE.md) includes all filters,
details, sanitized sample IDs, source-to-domain fields and exact enablement steps.

## Delivered files and behavior

- `travel_crawlers/agencies/hipersia/normalize.py`: `hipersia-public-v4`; explicit
  member meal vocabulary with raw unsupported labels; group transport choices and
  offer links; owned exact fixed departure scope; duration variants/offer origins;
  partial group durations kept off the product-wide fallback; slash-format windows
  kept imprecise; exact grouped fractional decimal amounts retained; publication
  metadata separated from qualifying current listing fields.
- `tests/test_hipersia_filters.py`: eleven tests using real archived templates and
  controlled relationship variants, with persisted catalog/export round trips.
- `scripts/audit_hipersia_filters.py`: max-twelve offline replay into a separate
  diagnostic catalog, real filter functions, source checksums, process measurements,
  optional one-page known-profile CDP/local UI checks and source/output comparison.
- `docs/HIPERSIA_FILTER_CONGRUENCE.md`, `docs/HIPERSIA_CRAWLER.md`, the Hipersia
  evidence/count entries in `openspec/README.md`, this change and its synchronized
  `hipersia-archive` deltas.

No Tahagasht code, public agency literal, frontend, live quote region, credentials,
customer archive or deployed service was changed. Prior dirty Hipersia work stayed
intact. Worker_1's committed live quote work was present in the final baseline
(HEAD 90b96e2); this worker made no commit, stash, push, deploy or service restart.

## Commands and actual results

```text
.venv/bin/python -m unittest tests.test_hipersia_filters tests.test_hipersia_relationships tests.test_hipersia tests.test_hipersia_lifecycle tests.test_travel_crawlers tests.test_travel_catalog tests.test_telegram_tours -q
89 tests, all passed, 3.418 seconds.

.venv/bin/python -m unittest discover -s tests -v
282 tests run, 281 passed, 1 skipped, 35.726 seconds.
```

The skip was `test_tahagasht.DOMTests.test_actual_browser_parser`, which requires
`TAHAGASHT_TEST_CDP`. It was not presented as passed. Separate Hipersia/UI CDP
checks below completed. Private logs are in `var/hipersia-filter-congruence/`.

```text
.venv/bin/python scripts/audit_hipersia_filters.py --archive var/hipersia-relationships/completed-replay.sqlite3 --output var/hipersia-filter-congruence/final --observe
12 saved bundles imported; zero failed; source/catalog integrity passed;
30 original capture rows unchanged; two source pages and local UI completed;
operator tabs preserved; no pending CDP observation.
```

The input's original capture-row digest stayed
`011fb55f9c62828bbf46e8b47a34319e3e6a9913f49babdb8e83f280c42dd3d0` before/after
the copied archive replay. The source archive was opened read-only. Checkpoints,
source archive copy, normalized catalog and public exports remain separate. There
were zero HTTP requests/clients during normalization (client construction was
patched to raise if attempted). Immutable history and source observation times
were retained. Parser remains `hipersia-html-v3`; changed normalization is v4.

## Live/CDP scope and resource measurements

The final attached-browser observation started at
`2026-10-12T03:31:30.014180+00:00` (private `final/cdp.json`).
It used `BrowserLane` and Playwright attachment to `http://127.0.0.1:9339`, one owned
page in the existing profile and no substitute Chrome. Public source detail
`90907` had two blank-label per-person IRR+USD rows and explicit historical
1401/11/20 origin/transport text; `109102` had two four-star/four-night hotel clauses
and no rate table. Independent DOM titles, price rows and China's hotel names
matched normalized saved output. Only two document GET/200 responses were observed;
no relevant XHR/fetch API occurred in those visits. Traffic metadata excluded
headers, cookies and opaque identity. No booking or date/party quote was attempted.

The local app used an isolated test identity and a diagnostic Hipersia-only catalog,
with zero actual public cards because Hipersia is gated and unqualified. The actual
rendered UI exposed twelve filter inputs, six sorts, stars 3/4/5, Gregorian exact
date and IRR labelled تومان, without legacy archive controls. Separate explicitly
historical public-response fixtures displayed Brazil and China programs and hotel
facts; they did not change production loading/eligibility or establish inventory.
390px screenshots were inspected. Existing Chrome tabs remained; only the owned
page/listener and temporary local app server were cleaned up.

The first diagnostic attempt encountered a fixture lookup KeyError for URL-encoded
tour IDs after successful source/filter checks. Its lookup was corrected; run-2
passed, and the final run confirmed updated publication/current fields. Total
source visits across all three attempts: six document GETs, sequential, >=0.8s
pacing. These observation visits are separate from the zero-request offline import.
No full crawl or new agency source archive collection ran.

Final offline replay/audit measurements (one process, concurrency one, at most
twelve normalized tours): monotonic elapsed **0.683049 seconds**, process CPU
**0.461069 seconds**, Linux `/proc/self/status` **VmHWM 72,280 KiB** (about 70.6 MiB).
The measured interval includes import, filter diagnostics, export and integrity
checks, after SQLite backup. VmHWM covers interpreter/imports and the whole offline
process high-water mark. Chrome and deployed services are excluded; no browser
CPU/RAM or idle pool benchmark is claimed. Existing crawler transport bounds and
pooled paced HTTP collection are unchanged.

## Remaining incongruence and follow-up

All twelve records have unknown positive current status, absent current check/URLs,
and zero comparable adult double-room prices. Four named hotels across two tours
are preserved, but zero real offers have hotel/transport/date bindings demonstrated
by their price-group ownership. Four products retain historical fixed departures,
six are on-request and two have no schedule. No member meal code or future fixed
departure is evidenced in this saved sample. Missing aliases, traveler/room rates
and live quotations remain explicit unknown/unsupported facts, not defaults.

A separate synthetic diagnostic reproduced the unchanged app's product-level
origin limitation: product 123 has owned تهران and تبریز alternatives; requesting
تهران + bus + nine nights returned its تبریز-owned offer. Correct origin ownership
is now preserved in the bundle, but enabling Hipersia must separately make the
consumer honor it with Tahagasht preservation tests. The app was not changed here.

Existing `scripts/check_telegram_tours_ui.py` and date/duration helpers were read
but not run unchanged because they launch substitute headless Chrome. This order
used their isolated-app/test-auth strategy through the required operator CDP
instead. `check_telegram_tours_public.py` reads deployment credentials and was not
run; no deployed app smoke test is claimed. Source evidence and local/UI checks
are bounded, not exhaustive source coverage.

## OpenSpec completion

`openspec validate align-hipersia-tour-filter-semantics --type change --strict
--no-interactive` passed. `openspec archive align-hipersia-tour-filter-semantics
--yes` completed normally, synchronizing two added requirements into
`hipersia-archive` and preserving the four earlier requirements and nineteen
scenarios. The resulting capability has six requirements and twenty-eight scenarios.
`openspec validate --specs --strict --no-interactive` passed all 26 canonical specs,
zero failures. Archive path:
`openspec/changes/archive/2026-10-12-align-hipersia-tour-filter-semantics/`.

No required implementation/live check remains pending. Source support and future
enablement work are recorded limitations, not uncompleted tasks in this audit.

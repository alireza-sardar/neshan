# Verification — 2026-10-12

## Root cause and scoped source observation

Attached Playwright to the existing operator Chrome at `http://127.0.0.1:9339`
under the project browser lane. In one owned anonymous 390 px context, navigated
to public trip `https://dalahoo.com/trip.cfm?id=33675` at
`2026-10-12T17:55:42Z`. The first `.itinerary .eachday .dish p` had three
direct children: a narrative text node ending in `می‌کنیم.`, an icon-only
`span` containing `i.fa-bed`, and a text node `= اتوبوس`. The observed
navigation returned one HTTP 200 document response and no itinerary XHR/fetch
in this visit (3.138 s). Existing operator tabs stayed open; only the owned
context and lane were closed. A second owned context parsed the live rendered
HTML with the changed extractor: original first-part text still includes
` = اتوبوس`; display lines are the narrative, `اتوبوس`, and
`حدود 8 ساعت در وسیله نقلیه` (67,160 HTML bytes; 0.0381 s parser elapsed).
This is one detail template observation, not a site-wide audit. Existing safe
HTML fixtures also contain a nested icon-plus-equals variant.

`Node.text()` had flattened descendants and whitespace, so the decorative
source separator became sentence punctuation in stored itinerary
`description`. The new extractor keeps original `part.text` and
`program.text` unchanged for evidence/review fingerprints while adding
source-ordered display lines. Old parsed captures without these lines retain
their original descriptions until recaptured.

## Saved-data and rendering scope

Read-only query of `var/travel-catalog/catalog.sqlite3`: Dalahoo has 909
stored bundles/2,107 itinerary days, with ` = ` in 690 days. Among 110
currently eligible Dalahoo bundles, 25 tours/62 of 205 days carry it.
Tahagasht has 472 stored bundles/544 days and **zero** descriptions with
` = `. No shared catalog write occurred.

A private temporary catalog containing freshly parsed fixture 33612 returned
v2 `itinerary_days[0].description` with three source-ordered newline
fragments. At 390 px, an owned attached-browser context rendered this text
using the existing `unified-tours.css`: computed `white-space: pre-line`,
and the three line tops were 28, 57 and 86 px. This was a local rendering
check at `2026-10-12T17:59:01Z`, not a deployed UI check. Deployment was
explicitly excluded.

## Commands and outcomes

- `.venv/bin/python -m unittest discover -s tests -p 'test_dalahoo*.py' -v`:
  68 passed.
- `.venv/bin/python -m unittest discover -s tests -v` (invoked in an
  isolated subprocess to retain the final summary): 428 tests, OK,
  1 existing skip, 50.287 s test runtime on the final code.
- All 53 day parts in retained Dalahoo safe HTML fixtures preserved their
  non-whitespace, non-decorative-equals character sequence after extraction.
  The synthetic fixture separately verifies that a literal prose equals sign
  stays visible.
- `openspec validate preserve-dalahoo-itinerary-structure --type change
  --strict --no-interactive`: valid.
- `git diff --check`: passed.

Normal validated archive completed as
`openspec/changes/archive/2026-10-12-preserve-dalahoo-itinerary-structure`;
the three deltas synchronized into canonical specs. Post-archive
`openspec validate --specs --strict --no-interactive` passed 27/27 specs.

For a bounded parser-only workload, 100 parses of the 19,089-byte fixture
`detail-33612.html` took 2.045 s elapsed / 2.045 s process CPU and the fresh
Python process reached `VmHWM: 27008 kB` via `/proc/self/status`. This
excludes Chrome and network. The live check used one document navigation,
one owned browser context at a time, and no booking request. Runtime
collection retains existing page/node/day/dish/text/request limits and pooled
HTTP transport; a production recrawl was not run.

## Deployment limitation

Stored Dalahoo details remain flattened until an approved, bounded source
recapture and normalized catalog save. The command and projection consistency
steps are in `docs/DALAHOO_CRAWLER.md`. The incremental catalog save updates
the v2 projection; no projection schema version bump is needed for itinerary
text. Neither a shared-catalog recapture/rebuild nor a service restart/deploy
was performed.

## Approved bounded recapture — 2026-10-13

The owner approved recapturing the 25 then-current Dalahoo tours whose
persisted itinerary descriptions contained the decorative ` = ` artifact.
Before the run, a read-only catalog query found exactly 25 affected eligible
tours, 109 eligible Dalahoo tours overall and 113 current v2 offers. Online
SQLite backups of the catalog and Dalahoo archive, the exact public URL cohort,
and before/after evidence are retained privately under
`var/verification/dalahoo-itinerary-20261013T033840Z/`.

One HTTP-only `dalahoo crawl` invocation used the production archive and
catalog, 25 repeated `--url` arguments, `--max-tours 25`, `--force-refresh`,
`--max-requests 40`, `--seconds 300` and `--delay 0.8`. It refreshed the three
primary listings and seven sitemap maps, then collected only the 25 selected
detail URLs. Its events reported 25 discovered, 25 saved, 0 skipped and 0
failed; exit status was 0. Actual resource figures from that fresh process:
36 HTTP requests, 3,232,292 decoded bytes, 122.839 s elapsed, 7.875 s process
CPU, and `/proc/self/status` `VmHWM` 92,136 kB. Active HTTP concurrency
peaked at one request, with connection pool limit two and 4 MiB response cap.
These CPU/memory figures exclude the already running Telegram service.

Three day-one checks of public source text in the catalog:

| Tour | Before | After |
| --- | --- | --- |
| `33374` | `می‌کنیم. = پرواز` | `می‌کنیم.\nپرواز` |
| `33612` | `می‌کنیم. = اتوبوس حدود 8 ساعت` | `می‌کنیم.\nاتوبوس\nحدود 8 ساعت` |
| `33675` | `می‌کنیم. = اتوبوس حدود 8 ساعت` | `می‌کنیم.\nاتوبوس\nحدود 8 ساعت` |

All 25 selected catalog bundles are persisted and none retains ` = ` in
itinerary descriptions. Among currently eligible Dalahoo tours the affected
count is now zero. The v2 detail backend for `33675` returns the same ordered
newline fragments. Another 187 stored historical or noncurrent Dalahoo tours
still have the old artifact; they were outside this approved current-offer
cohort and are not published as current.

Current Dalahoo v2 offers fell from 113 to 112 (eligible tours 109 to 108).
The removed offer belongs to `33390`: its refreshed page has no enabled
matching registration and reports nonpositive capacity, so the positive-source
classifier correctly excluded it. Primary listing candidates also changed
from 139 to 137; the two omitted listing IDs were not the removed current
offer. Read-only `UnifiedTours.meta()` returned دالاهو with 112 current offers,
`stale: false`, no Dalahoo warnings and search agency state `ready`.

An anonymous HTTP `GET http://127.0.0.1:8787/api/tours/v2/meta` returned 401
because that route requires a Telegram Mini App session. No session cookie or
credential was read for this check, so authenticated local-service HTTP health
remains unverified. The shared catalog and archive passed SQLite
`PRAGMA quick_check` (`ok`) and `foreign_key_check` (zero violations). No
operator Chrome tab or deployed service was touched or restarted.

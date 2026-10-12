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

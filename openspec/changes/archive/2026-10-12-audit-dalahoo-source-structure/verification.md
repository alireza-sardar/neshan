# Verification: Dalahoo structure audit

Date: 2026-10-12. Audit-only delivery; no provider/catalog import/app admission, booking, deployment, service restart or operator browser restart. Parent `$agc` and `$agc-init` applied. All live observations used the existing loopback CDP with BrowserLane, an owned anonymous context/page and preserved operator targets.

## Delivered files

- `docs/DALAHOO_SOURCE_AUDIT.md`: URL/template map, field ownership/cardinality, exact locations/date/price qualifications, observed request semantics, transport/resource decisions, capability gaps and future provider acceptance blueprint.
- `scripts/audit_dalahoo_source.py`: bounded anonymous GET/public DOM diagnostic. Public template/parameter allowlist; scoped redirects; streamed 4 MiB cap, timeout/budget/pacing, incremental private sanitized evidence; public preview only, non-GET/mutation requests blocked, no form submission. Imports/help do not collect.
- `tests/test_dalahoo_source_audit.py`: synthetic scope/mutation/secret-key rejection, URL sanitation, form-value/bank/comment/script omission, table spans and retained collection limits.

No canonical behavior was modified: `crawler-audits` preservation deltas are exact copies of the complete existing “Evidence limitations” and “Agency observation through known-profile CDP” requirements/scenarios. A programmatic section comparison passed. Normal archive must synchronize these identical sections; no skipped synchronization.

## Live scope and comparisons

Private ignored diagnostics: `var/health/dalahoo-source-audit/`.

- Homepage, robots and sitemap index; all six child sitemap documents, 3,670 records / 3,669 unique URLs.
- Four primary Persian categories, 18 style categories, five campaign entry URLs (`type=10&id=2..6` plus direct New Year page), destination index and representative domestic/foreign destinations.
- Representative main details: `33417`, `33612`, `33372`, `33375`, `33617`, `33670`, visa `19260`, expired `31359`; English index/list/detail `89`, actual linked page 2 and comparison/definition/history popup paths.
- Browser public previews: online 1→2 passenger totals for `33417` and `33617`, temporary reservations for these and international samples; no form submitted. Source XHR/fetch inventory requests absent in these observed control paths, not a site-wide API absence claim.
- Native date/group/photo buttons toggled preloaded HTML. Source season/multi-day links observed and retrieved anonymously. English page 2 changes article links. Broken history popup and seasonal links are soft-404 despite HTTP 200.
- CDP/HTTP semantic assertions: `33417` 4 facts, `33612` 4, `33372` 5, `33375` 4, `31359` 2; **19 facts agree** across independent rendered/anonymous captures. Compared year-qualified dates, rate/meal variant, time/hotel, child unavailability and expired status. This is a semantic check of source observations, not verification of an unimplemented normalized provider.
- `.trippack` primary candidate union: 146 unique tour IDs (3 foreign + 67 domestic + 76 short tours). Visa category 119 IDs excluded. Navigation count 37 is not the observed one-day card count; do not use it as a completion bound. None of these is a confirmed inventory or normalized bundle count.
- Screenshot `variants-browser/browser-02.png` inspected visually: primary South Africa headline is available/from 12 آبان1405, distinct from the unrelated cultural-event banner above it. Other screenshot/DOM captures retained privately.

## Actual resource measurements

Each reproducible batch writes `metrics.json`: monotonic elapsed, `time.process_time()` CPU and `/proc/self/status` VmHWM for Python. No shared-Chrome or driver memory/CPU measurement. Browser-owned concurrency 1, HTTP active concurrency 1 / pooled connection ceiling 2; HTTP requests paced ≥0.75 seconds. Overall initial audit bounds: ≤40 browser navigations, ≤80 HTTP requests, ≤20 minutes source investigation, 30-second request timeout, 4 MiB decoded response/DOM cap.

| Batch | Requests / browser navs | Elapsed seconds | Python CPU seconds | VmHWM KiB |
| --- | ---: | ---: | ---: | ---: |
| home-browser | 1 nav | 5.394 | .193 | 59,624 |
| index-http | 2 requests | 2.437 | .019 | 50,624 |
| census-http | 13 requests | 38.018 | 1.116 | 65,340 |
| styles-http | 27 requests incl. redirects | 70.325 | 1.094 | 60,220 |
| core-browser | 11 navs | 180.713 | 1.865 | 99,988 |
| details-http | 9 requests | 26.696 | .531 | 55,244 |
| interactions | 5 navs, metadata inspection | 13.886 | .299 | 43,152 |
| variants-browser | 6 navs | 24.589 | .821 | 66,524 |
| support-http | 7 requests incl. redirect | 12.771 | .167 | 52,328 |
| previews-browser | 6 navs | 68.592 | 1.032 | 66,864 |
| history-http | 2 requests | 4.940 | .081 | 51,728 |
| final-browser | 5 navs | 25.623 | 1.225 | 75,024 |
| filter-http | 4 requests | 25.116 | .431 | 59,012 |
| filter-browser | 6 navs | 33.577 | 1.272 | 78,460 |
| field-owners HTTP | 2 requests | 3.220 | .037 | 45,448 |

Additional ancillary probes: 2 static scripts (65,622 complete bytes), 1 listing owner inspection (114,363 bytes), 2 discarded partial-read requests. These have no CPU/elapsed measurement. Successful complete field-owner bodies: 118,999 bytes. Instrumented folder batches: 64 requests and 4,606,286 complete bytes. **Global source totals: 71 HTTP requests, 4,905,270 complete decoded bytes, 40 browser navigations.** Incomplete discarded bytes/browser resources are excluded. Recorded elapsed sum **535.897s**, CPU **10.183s**, plus unmeasured ancillary probes. Overlapping HTTP/browser batches mean this sum is not end-to-end elapsed. Peaks are maximum process high-water values, not sums of peaks or production guarantees.

The initial budget covered source observations; subsequent offline documentation/testing/validation did not issue source requests. No bounded scan is presented as an exhaustive 800-page crawl.

## Failures and limits

- One self-contended lane acquisition failed before creating/navigating a page; subsequent work was sequential and preserved operator targets. No substitute browser was launched.
- Three early screenshot timeouts overwrote their first-pass DOM summaries; all three pages were successfully re-observed (`variants-browser`). Four later screenshot timeouts are nonfatal and retained DOM/network evidence; individual images absent. Required structural observations were completed independently of these images.
- An ancillary experimental single `content.read(n)` call returned a partial body and one decode failed. Those interpretations were discarded; a capped chunk stream re-observed both details and preserved complete owner evidence. The delivered HTTP collector uses the bounded chunk stream.
- Some public source paths are broken; sold-out detail selector, account-bound rates, personal discount calculations and payment behavior are unverified/out of scope. English itineraries have no verified current fixed departure, and secondary price/duration teasers are inconsistent. Every historical tour/blog/English page was not visited. These are explicit source/coverage limits, not pending required audit observations.
- No normalized Dalahoo bundle or production resource benchmark exists yet. Developing and admitting the provider is a separate change with its own qualification, fixtures, CDP comparisons and resource verification.

## Commands and outcomes

1. Repeated bounded live batches, for example:
   `.venv/bin/python scripts/audit_dalahoo_source.py --mode browser --preview --url 'https://dalahoo.com/tourlist.cfm?type=1' --url 'https://dalahoo.com/trip.cfm?id=33417' --output var/health/dalahoo-source-audit/previews-browser`
   and HTTP mode for observed public links. Actual batches/evidence scope above. Screenshots and semantic facts captured; no secrets retained.
2. `.venv/bin/python -m unittest tests.test_dalahoo_source_audit tests.test_travel_crawlers -v`: **11 passed** (final focused rerun .472s).
3. `.venv/bin/python -m unittest discover -s tests -v`: **298 run in 41.095s, 297 passed, 1 skipped**. The skip is `test_actual_browser_parser`, requiring opt-in `TAHAGASHT_TEST_CDP`; not a failed or passed Dalahoo check. Log `var/health/dalahoo-source-audit/baseline-tests.log`.
4. `.venv/bin/python scripts/audit_dalahoo_source.py --help`: success without collection.
5. `git diff --check -- <own files>`: passed; unrelated shared-tree edits left untouched.
6. `openspec validate audit-dalahoo-source-structure --type change --strict --no-interactive`: passed. Normal validated archive and canonical validation results recorded below after execution.

Archive completed normally with `openspec archive audit-dalahoo-source-structure --yes`: complete tasks, 2 unchanged preservation requirements synchronized; no canonical `crawler-audits` diff. `openspec validate --specs --strict --no-interactive`: **26 passed, 0 failed**. Unrelated shared-tree changes were not edited/staged.

Final review applied the concurrently updated `AGENCY_SOURCE_QUALITY.md` to the existing observations and added the report's per-template qualification matrix: 8 Persian details (6 candidate active / 2 excluded), 1 undated English detail and 2 destination panels outside current scope. Restricted HTTP prototype recommended, registration withheld until normalized implementation acceptance. No additional source requests or invented field defaults. Closeout design records this evidence-only clarification; preserved canonical contracts remain unchanged.

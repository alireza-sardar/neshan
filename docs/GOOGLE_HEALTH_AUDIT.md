# Google Maps integrity and health audit

## Update: Isfahan capture fixes, 2026-10-08

Version 0.6.1 passed **99 automated tests**, including local Chrome DOM
regressions for reviews/photos that appear only after a first panel scroll,
budget cutoff/resume, exact place identity during view reuse, bounded automatic
retries, explicit limited-resource retries and place-grouped scheduling.
Ruff, Python compilation and `pip check` also passed.

Live recovery used an isolated copy of the `بردگیم` / Isfahan province checkpoint:

- All five initially empty review collections recovered: 103, 84, 4, 2 and 1 IDs.
  The export increased from 256 to **450 distinct rating/review IDs**, matching
  the displayed aggregate count. No collected text is marked truncated.
- Four initially empty photo-gallery attempts now collect rendered media and
  stop conservatively at stalled lists. Total media increased from 808 to **815**.
- All **182 explicit clock gaps** were repaired; source observation timestamps
  are preserved when normalizing cached labels.
- All 104 original place IDs remain. JSON/SQLite, identity, geometry, timestamp,
  resource counts, review/media deduplication and photo ownership checks passed.
- A fresh one-place full-mode check completed with four enrichment actions and
  four reused detail views. A separate discovery check reported its single-place
  DOM fallback and phase-specific warning counts.
- The cached HTTP API matched all 104 corrected payloads, including 450 review
  IDs and 815 media records. Health returned HTTP 200 with the browser lane free.
- Chrome target IDs before/after the final live check matched; owned pages were
  closed and operator pages preserved.

Review recovery used 182 actions; the four photo retries used 29. Original JSON
and the original query checkpoint were preserved. Corrected output is
`google-locations-fixed.json`; its resumable checkpoint is
`var/health/google-boardgame-fixed/recovery.sqlite3`. Evidence is under
`var/health/google-boardgame-fixed/`.

**Remaining limits:** 32 discovery tiles remain pending and 55 photo collections
remain limited. This work does not establish exhaustive province coverage or
verify all candidates as boardgame businesses. Google still emits an observed
primary-search-format warning on the tested single-place redirect; the public
DOM fallback succeeded and validated CID details matched. New diagnostic counts
make that fallback visible; unknown response variants are not declared fixed.

## Earlier audit: 2026-10-07

Date: 2026-10-07. Environment: Python 3.14.4, Playwright 1.63.0,
aiohttp 3.14.4, Chrome 152.0.7977.75, CDP 1.3 on port 9339.

## Results

| Check | Result |
| --- | --- |
| Automated suite, including existing Neshan tests | 71 tests passed |
| Ruff on Google modules, tests and audit scripts | Passed |
| Installed dependency integrity (`pip check`) | Passed |
| Existing Google checkpoints | All five SQLite integrity checks passed; 91 stored records across the checkpoints |
| Stored record and job invariants | No invalid JSON, mismatched IDs, orphan jobs, invalid job states, out-of-area coordinates, duplicated stable media IDs, or reversed observation timestamps found |
| Fresh live discovery and full enrichment | Passed |
| Deliberate budget cutoff and checkpoint resume | Passed; one pending resource resumed without repeating discovery |
| Live CLI export and cached HTTP export | Both matched the resumed location data; HTTP 200 |
| Live health endpoint | HTTP 200 with valid Chrome metadata |
| Chrome ownership | Existing operator tabs preserved; owned pages closed |
| Persian province search | Tehran province resolved and returned 20 in-area locations with one discovery action |
| Empty search | Both English and Persian UI searches returned zero locations without errors after fixing detection |
| Single-place redirect | Passed; one matching place and validated CID details |

The fresh pharmacy run used one discovery action and 12 enrichment actions,
then 39 enrichment actions on resume. It retained **64 distinct reviews**,
including 34 original comments and 29 translations; no comments were marked
truncated. It retained **17 photos**, 12 attributes and seven dated opening-hour
entries. About was collected, Menu was unavailable, photos remained limited,
and review collection reached the displayed total with all visible comments
expanded. No live 429 responses occurred.

The Persian province probe deliberately used a single tile and one batch. Its
terminal tile remained limited. Its successful status describes completion of
that small configured scan, not province-wide completeness.

## Issues fixed during the audit

- Invalid continuation wrapper bodies now produce a sanitized protocol error.
- Malformed optional place fields stay inside the protocol error boundary.
- Malformed URLs and invalid DOM-link coordinates are rejected safely.
- Nonfinite optional numbers cannot escape as invalid JSON; invalid calendar
  dates and `24:30` clock values are not exported as valid dates/times.
- A photo ID that bridges two earlier URL observations coalesces the records
  while retaining author metadata and URL variants.
- Unexpected UI failures retain partial records, action counts and pending work.
  Discovery totals include actions consumed by a failed tile.
- A persisted cooldown consumes no UI budget before an action is attempted.
- Failed-place counts now count distinct places rather than failed resource jobs.
- JSON file exports use an atomic replacement, file sync and directory sync.
  The previous file survives a failure before replacement.
- Health checks require Chrome CDP metadata and detect the shared browser lock.
- Empty-search detection recognizes the observed English “can't find” and Persian
  “نمی‌تواند … را پیدا کند” messages, including Persian zero-width separators.
- Business-link redirects still exclude Google account URLs after unwrapping.
- Cleanup attempts each owned resource even if an earlier close fails. It retains
  the crawl's action counts and reports sanitized cleanup warnings.
- The research helper no longer prints whole-page text or parent HTML that could
  expose operator UI state; unknown structures are reported by shape only.

Regression tests exercise these failures, saved cooldowns, consent challenges,
invalid/unreachable CDP health, and serialization of concurrent HTTP searches.
An actual Chrome DOM fixture also verified Persian review stars, original text,
Local Guide status, More-button detection, owner responses and public contacts.

## Evidence and reproduction

The audit outputs are under `var/health/google/`:

- `tests.log`: final automated suite output.
- `checkpoint-integrity.json`: checks of the five pre-existing checkpoints.
- `cutoff.json`, `resumed.json`, `live-summary.json`: fresh bounded crawl and resume.
- `cli-export.json`: real installed CLI export.
- `persian-province.json`: Persian province search.
- `empty-search-en.json`, `empty-search-fa.json`: successful empty searches.
- `single-place.json`: discovery and details after a single-place redirect.

Run the checks described in [Google Maps usage](GOOGLE_MAPS.md). The live health
script uses an isolated checkpoint; existing query checkpoints and Neshan output
were inspected without modification.

## Remaining limits

Some fresh search responses still produced the sanitized warning
`Google Maps primary search list changed`. Validated initialization-state or
public DOM-link fallbacks succeeded, and subsequent CID details matched the
requested place. The warning remains visible: this audit does not establish that
every private response variant is parsed.

Google's ranked results have no authoritative total; viewport searches are a
geographic bias. Nationwide completeness is unproven. Photo collection remains
limited, and “complete” review coverage is relative to the displayed total at
observation time. Cached records are cumulative; deleted or edited Google records
are not an authoritative synchronized inventory.

Fields absent from Google or outside recognized public schemas remain absent or
null. Relative dates and current opening status are snapshots. The tests verify
only the installed versions and current observed UI, not future Google changes.
Rate limits, cooldown persistence and consent handling were simulated
deterministically; no rate limit or CAPTCHA was deliberately provoked. Health
endpoint success establishes local Chrome readiness, not Google authorization
or uninterrupted service availability.

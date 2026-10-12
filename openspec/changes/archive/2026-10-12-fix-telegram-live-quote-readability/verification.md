# Verification — 12 October 2026

## Delivered scope

Frontend-only live quote readability: validated Persian Jalali civil dates/24-hour clocks, explicitly labelled Tehran expiry, bidi-isolated flight route/code/number/time fragments and plaintext options, scoped unordered room rows with counted repeated descriptions. Exact airports, leg order, separate offers, allocations, price amounts/math, confirmation and API/provider behavior are preserved. No backend or crawler file changed.

## Source and reproduction

Read the quote/provider/API contracts, renderer/list styles, existing isolated UI check and deployment scripts. Used `BrowserLane` and Playwright over existing loopback CDP 9339, without launching/restarting Chrome or touching operator pages.

- Owned anonymous source context on `https://www.tahagasht.com/tours/istanbul-tour`, economic card, Tehran/all-airports to exact IST, two adults/one room, 14–17 October 2026. Set public date DOM inputs as read by the native source search and clicked its search button; an owned popup rendered the results. Captured one combined `POST /api/rest/airhotelsearch` HTTP 200 and whitelisted timestamp/flight-number fields only. Native page displayed outbound `18:00 / 20:25` and inbound `10:50 / 14:15`, identical to the offset-free response `2026-10-14T18:00:00` etc. No universal airport timezone was asserted. The source timezone remains unspecified in the UI. Ancillary browser asset/API traffic was not fully counted.
- Separate anonymous pooled HTTP replay used the observed card constraints and existing quote engine (diagnostic config override, no catalog writes/persistence). Two POSTs: combined search, then selected-hotel rooms. Returned partial/truncated results with 20 capped flights and 30 capped offers for New City Hotel Istanbul. This is a single sampled query, not exhaustive inventory.
- The real public quote was replayed through `create_app` in an isolated local test server/catalog with synthetic test identity. No deployment credentials, user/job database or production quote endpoint were read. Initial 390/1280 images clearly show the raw reordered ISO datetimes and ordinal `.1` next to the English room name.
- After checks use the identical real public result, same local UI, same widths; inspected saved phone/desktop images. Routes read from right-hand origin through left arrow to destination; dates/clocks stay legible and room facts use a clean bullet. Synthetic checks preserve two separate offers, consolidate two repeated rooms into `۲ اتاق`, retain a distinct meal row and omit empty/null facts. The initial timezone comparison also exposed a shared `dateText` date-only day shift in Pacific/Kiritimati; quote query facts now use a scoped civil-date formatter mode, leaving unrelated display helpers untouched.

Sanitized diagnostic evidence (not committed) is under `var/health/quote-readability/`: `source-card.json`, `source-time-observation.json`, `source-results-text.txt`, source screenshots, `public-result.json`, `before-dom.json`, `before-390.png`, `before-1280.png`, `after-dom.json`, `after-390.png`, `after-390-flights.png`, `after-1280.png`, `after-1280-flights.png`, `synthetic-repeated-rooms-390.png`, test logs and resource JSON. Quote data is a dated observation, not current inventory after expiry.

## Commands and actual results

- `node --check telegram_web/assets/tours.js`: passed.
- `.venv/bin/python -m unittest tests.test_telegram_quote_readability tests.test_tahagasht_quotes tests.test_telegram_tours -v`: **26 tests passed**. Executes actual frontend formatter with minimal child environment (timezone only): UTC, America/Los_Angeles and Pacific/Kiritimati; midnight/fractions/positive and negative offsets/UTC, invalid dates/clock fields/missing values, civil query dates and Tehran expiry. Existing price/cache/admission/party/API/CSRF/current-eligibility/Maps-quota tests pass.
- `.venv/bin/python scripts/check_telegram_live_quotes_ui.py --replay var/health/quote-readability/public-result.json`: passed at **320/390/1280**, three browser zones; same public quote screenshots, deterministic missing/invalid/offset/repeated-room cases, distinct offer count, route visual coordinates, RTL bullet/logical padding, option isolation, no raw ISO/undefined/null/empty separators, no horizontal overflow or page errors. No source requests; all operator targets preserved. Latest result `ui.json`.
- `.venv/bin/python scripts/check_telegram_live_quotes_ui.py --output var/health/quote-readability/fixture`: passed deterministic original source schema flow, including Persian child-age input and its exact room request payload. No upstream requests.
- `.venv/bin/python -m unittest discover -s tests -v`: final **281 tests run, OK (one skipped)** in **36.762 seconds**. Existing `test_actual_browser_parser` requires opt-in `TAHAGASHT_TEST_CDP`; not enabled. Required source/CDP observation was performed independently as above. The first baseline hit worker_2's then-in-progress Hipersia test referencing missing `iter_bundles`; no Hipersia file was edited here. Worker_2 subsequently corrected it, and the rerun passed. Logs retain both outcomes; no skipped check is counted as passed.
- Scoped `git diff --check`: passed.
- `openspec validate fix-telegram-live-quote-readability --type change --strict --no-interactive`: passed before closure. Normal archive/canonical validation results are recorded below after execution.

## Measured resources and limits

Anonymous quote probe: **2 requests, 1,484,855 response bytes, one pooled connection, 17.392 seconds elapsed, 0.077 seconds Python process CPU, 67,012 kB VmHWM (65.44 MiB)**. Measurements: `PublicHTTP.metrics()`, `time.process_time()` and Linux `/proc/self/status`; includes Python provider parsing, excludes Chrome. Existing per-response 8 MB, 0.8-second pacing, no POST retries and quote resource bounds retained; no runtime collector change.

Latest replay UI check: **6.975 seconds elapsed, 0.322 seconds Python process CPU, 76,472 kB VmHWM (74.68 MiB)**, zero upstream quote requests, three owned contexts sequentially. Excludes shared Chrome and Playwright driver CPU/memory. Fixture check measured 6.275 seconds, 0.291 seconds CPU, 74,588 kB VmHWM. These workload figures are not browser/service-wide peaks or universal limits. No production rendering performance benchmark was performed.

## Release and remaining limitations

No deploy, push or service restart ran. The existing controller deploy command, subject to owner confirmation, is:

```sh
.venv/bin/python scripts/deploy_telegram_tours.py --max-wait 2400
```

It waits for active searches before restarting the Mini App. Existing hosting serves assets directly from this working checkout; updated assets may therefore be returned on a subsequent fetch without a restart. A controlled production deployment/health check remains outside this order. The source airport timezone contract is still unknown; offset-free values are explicitly preserved and labelled, rather than guessed. Native select labels remain single-line; the cards display the full selected route/date facts.

## OpenSpec closure

`openspec archive fix-telegram-live-quote-readability --yes` completed normally on 12 October 2026, synchronized the full retained requirement into `openspec/specs/telegram-tour-browser/spec.md`, and moved all reviewed artifacts here with tasks complete. `openspec validate --specs --strict --no-interactive` passed for all canonical specs. No behavioral synchronization was skipped.

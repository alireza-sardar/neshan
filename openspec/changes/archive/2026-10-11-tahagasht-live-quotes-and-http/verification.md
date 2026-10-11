# Verification — 11 October 2026

## Implementation

Shared Tahagasht provider hook and supported coverage; separate bounded live engine; authenticated current-tour/CSRF API and RTL date/party/hotel/flight UI. HTTP public-page/category transport, native exact-origin baseline/upcoming interpretation, offline source parsers, incremental checkpoints and report metrics. Preserved all existing catalogue/date/money/route contracts; static/group live quote flows remain unsupported.

## Source evidence

- Fresh known-profile Playwright/CDP source observation, owned anonymous context, existing port 9339 and shared BrowserLane. Three source templates: Taxim Hill category redirect, domestic Kish, W5-only Shiraz. Dates 2026-10-13–16, two adults/one room/Economy. Both combined and room flows captured. Six cookie-free HTTP replays returned 200, including explicitly empty nested domestic rooms. Source DOM and FlightHotelResult/HotelRooms/FlightHotelCard confirmed payload fields, tags, exact airport scope and equivFare+room finalAmount basis. Operator tabs preserved.
- Native domestic DOM: 24 cards, five exact origins. Anonymous THR baseline: 11 cards; upcoming: explicit empty. Collection verified every origin.
- Live engine five requests: those three templates, age-seven child and two rooms. Tagged Taxim hotel/rooms matched; domestic untagged association stays partial; W5 absent gives unavailable. Child and two-room requests returned rooms. Total nine POSTs/4,530,058 bytes/54.790 seconds/0.156 seconds CPU; no browser. Quote getrusage peak inherited runner memory and is explicitly unusable.
- Attached-CDP DOM comparison over latest archived item captures: **297 pages, 296 tours, one redirect; zero entity mismatches** after URL formatting/sanitization normalization. No network or production archive writes for this comparison.
- Six fresh HTTP snapshots (Europe, Portugal, domestic, Kusadasi and two WordPress canonical article pages) versus attached DOM extraction: entity facts match; tour snapshot differences are only equivalent URL serialization/sanitization. Forms, prices, packages, JSON-LD, dates, hotels/programs and article semantic fields match. Initial extensionless article redirects were rejected by HTTPS scope; canonical trailing-slash URLs succeeded. No claim about every future template.

## Efficiency and resume

Private diagnostic DB only. 12-request cutoff completed Europe (5) and Portugal (explicit 0), retained domestic pending. Next capped run 29 requests completed domestic (24) and two additional categories, outboard (176 eligible/189 raw) and emirates (explicit 0). Completed Europe/Portugal were not recollected. Separate staged sitemap and category checkpoints retained.

Combined: **41 requests, 7,640,810 bytes, 34.791 seconds, 4.464 seconds process CPU, Linux process VmHWM 115.86 MiB**. Connections <=2, body <=8 MB, starts >=0.8 seconds. Scope is five categories plus discovery/cutoff overhead, not exhaustive. The inherited getrusage maxrss 1,924.37 MiB was rejected as a measurement artifact. Source provenance, schema/selector/body errors fail safely; no unlimited queue or browser work on recurring HTTP path.

## Automated / UI checks

- `.venv/bin/python -m unittest tests.test_tahagasht_quotes tests.test_tahagasht tests.test_tahagasht_availability tests.test_tahagasht_card_prices tests.test_telegram_tours tests.test_telegram_controls tests.test_travel_crawlers tests.test_travel_catalog -q`: **83 tests, OK, one opt-in existing live-browser test skipped**. Required fresh source observation and attached-browser checks above were performed separately; skipped test is not claimed passed.
- New tests cover exact airline/airport matching, whole-party components/sum/unknown amounts, child allocations, nested empty/mismatched rooms, missing tags, TTL cache/coalescing/cancellation/admission, private SQLite observation, stream/body/scope/request bounds, baseline availability preservation and explicit sold-out override, CSRF/auth/inactive tour gates and Maps quota isolation.
- `.venv/bin/python scripts/check_telegram_live_quotes_ui.py`: **PASS**, isolated authenticated local server, deterministic source fixture, widths 320/390/1280, exact dates/Persian age, component basis/expiry, no overflow/page errors/source network requests; operator tabs preserved. Screenshot inspected; flex-label bidi layout defect repaired and rechecked.
- Python compilation and `node --check telegram_web/assets/tours.js`: passed.
- `git diff --check`: passed.

## OpenSpec and delivery limits

Strict change validation passed before archive. Normal validated archive and canonical strict validation are recorded in the final execution output. No CLI upgrade/generated integration regeneration, production deployment, credentials read, booking/payment or exhaustive all-date inventory scan. No production source archive, provider checkpoint or deployed catalog was modified by diagnostics. Historical audit document links to the current implementation/scope report.

Private evidence: `var/health/tahagasht-all-details/dated-flow.json` and `var/health/tahagasht-live-quotes/` (live results, collection metrics, parity, screenshots/UI output); not committed. Reviewed summary: `docs/TAHAGASHT_LIVE_QUOTES_AND_EFFICIENCY.md`.

Final workflow execution: `openspec archive tahagasht-live-quotes-and-http --yes` completed normally, synchronizing four added and two modified requirements across five existing capabilities. `openspec validate --specs --strict --no-interactive`: **26 passed, zero failed**. `openspec list`: no active changes. Final Python/JavaScript syntax checks and whitespace diff check passed.

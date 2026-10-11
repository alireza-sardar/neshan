# Verification — 2026-10-11

## Date interpretation and source evidence

- Independently converted 149 stored explicit Jalali dates using their recorded year/month/day: zero mismatches with stored ISO dates.
- Checked 47 return estimates against start plus published nights: zero arithmetic mismatches. This does not validate flight arrival dates or times.
- Counted 110 month/season window boundary records; their boundaries were not independently source-validated by this audit. The UI explicitly identifies them as windows, not exact departures.
- Live HTTP GET of the Kusadasi detail and category pages returned 200. The category's actual card for `kusadasi-iran-air-tour-6n` publishes `6 شب و 7 روز`, `ویژه پاییز 1405`, and `ویژه 22 و 24 مهر`, corroborating the saved source schedule. These departures convert to 2026-10-14 and 2026-10-16. Estimated returns are 2026-10-20 and 2026-10-22.
- Detail-page text alone does not provide a confirmed return flight schedule. A published offer also does not establish remaining inventory.
- Compact source/date audit and current card text: [date-verification.json](date-verification.json).

## Implementation review

- Runtime edits are confined to `telegram_web/assets/tours.js`: provenance labels, original schedule text, and deduplicated summary facts.
- No catalog values, variant IDs, hotel/offer associations, date/availability filters, crawler behavior or Maps jobs were edited.
- `docs/TELEGRAM_MINIAPP.md` explains the same date/duration rules as the UI.

## Meaningful checks

- `.venv/bin/python -m unittest tests.test_telegram_tours tests.test_travel_catalog -v`: all 37 tests passed, including yearless-date handling, calendar conversion, availability, routes and hotel/offer association checks.
- `.venv/bin/python scripts/check_telegram_tour_date_duration_ui.py`: passed against the compact saved ten-variant Kusadasi record and mechanism fixtures. Duration appears once in the general summary; all hotel/offer choices remain. Named/different durations survive; equivalent Persian/Arabic digits and whitespace deduplicate. Converted dates, estimated returns, windows, yearless dates, unknown methods and original return source text render correctly.
- `.venv/bin/python scripts/check_telegram_tour_empty_fields.py`: passed; known zero/false/partial fields, omitted unknown facts and ordered itinerary arrows remain correct.
- Isolated headless browser only; no operator Chrome/CDP lane used. Zero page errors, zero Maps quota consumed, no horizontal overflow at 320px or 1280px. The 390px Kusadasi screenshot was visually reviewed.
- Local UI evidence: `var/health/telegram-tours/date-duration/verification.json` and `kusadasi-mobile.png`.
- Strict change validation passed. Proposal, design, delta requirements, tasks, implementation and guide reviewed for consistency before archive.

## Publication

- Running service HTTP GET `/assets/tours.js`: 200, exact SHA-256 match with edited file, `Cache-Control: no-cache`.
- Service PID remained 1299556. No service restart, catalog reimport or active-job mutation was performed.
- Existing open app pages need a reload/reopen to execute the updated script.
- [publication-verification.json](publication-verification.json) records the checksum and service check.

## Scope limits

Date conversion validity is distinct from source freshness and actual inventory. This scoped fix confirms calendar/arithmetic correctness and correct rendering; it does not guarantee tour capacity or flight times, audit all seasonal boundaries, or run a new exhaustive crawl.

## Workflow completion

Normal validated archive synchronized both added requirements into the canonical tour-browser spec. `openspec validate --specs --strict`: all 25 capability specs passed, zero failures.

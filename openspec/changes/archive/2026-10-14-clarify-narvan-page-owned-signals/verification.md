# Verification — Narvan page-owned signals

Date: 2026-10-14. Scope: `/international/vietnam-tour/`, `/hesar-naseri-cycling/`, and a negative map-icon control at `/shiraz-tour/`. This is a bounded source check, not an exhaustive Narvan crawl or an inventory confirmation.

## Source observation

Playwright attached to the existing operator Chrome at loopback CDP `127.0.0.1:9339`. An owned page was opened and closed; pre-existing tabs and the Chrome profile were preserved. No cart or contact action was submitted. The supplied calendar (`data-id=0816f33`), Tehran map (`9cc0efe`), and cycling program (`e7f6a4a`) belong to the **cycling** page, not Vietnam. Its rendered month is Mehr 1405 and day 24. Vietnam has its own rendered 1–11 Azar 1405 calendar, 11 authored days, four named hotel/cruise headings, and a foreign-tour `شروع سفر` Telegram inquiry. Its return day names Tehran, while its outbound city is not stated. Shiraz's same icon pattern says Fars, demonstrating that the map icon is geographic context rather than a general origin field.

On the scoped Vietnam page load, the attached browser observed 113 same-host document/asset GETs and no same-host XHR/fetch. A bounded anonymous direct-HTTP comparison of the two details found pre-rendered `.ee-calendar-event` `data-start`/`data-end` records and each owning widget's `data-settings` month-name map. JavaScript generates the visible day cells. The numeric month `09` maps to **مهر** on the cycling page and **آذر** on Vietnam. Cycling's rendered future day also carries a `passed` CSS class. The parser uses the authored month map and treats styling/date-key disagreements as diagnostics. Captures and private database files remain under `var/narvan-dev/`; no contact identifier is in the normalized action evidence.

## Private persisted check and resources

The affected details were force-refreshed into private `verification-signals-archive.sqlite3` and `verification-signals-catalog.sqlite3` under `var/narvan-dev/` using one pooled HTTP connection, one active request, a 0.8 s minimum delay, 30 s request timeout, 2 MiB response cap, two-request cap, and 60 s wall-time budget. The two-detail run made **2 requests**, received **846,455 bytes**, took **1.573 s** elapsed and **0.334 s** process CPU, and reached **66,272 kB VmHWM** in its fresh process. Chrome is excluded from those process measurements. Subsequent cached normalization made **0 requests**, took **0.072 s** elapsed and **0.051 s** CPU, with **61,832 kB VmHWM**. These are representative measurements of two details only.

Persisted cycling result: 24 Mehr 1405 / 2026-10-16, Tehran city origin and return, exact meeting point unknown, reviewed حصار ناصری visit, bicycle source text with shared `other` mode. Calendar status valid; one numeric-key/month-label mismatch. Current-offer status remains false because the inquiry is not a verified booking state and the product amount has no established traveler charge basis.

Persisted Vietnam result: 1–11 Azar 1405 / 2026-11-22 through 2026-12-02, calendar valid without a key mismatch; 24 reviewed ordered visits; four named hotel/cruise identities and five ordered stay segments, including a second Hanoi segment. Segment nights stay unknown. Return is Tehran; outbound origin remains unknown. USD package base, visa and estimated airfare remain separate. Current-offer status remains false for unverified international reservation state, inquiry-only contact, and unknown exact outbound origin. The source's Telegram action was not promoted to available inventory.

## Automated checks

- `.venv/bin/python -m unittest tests.test_narvan -v` — 26 tests passed.
- `.venv/bin/python -m unittest discover -s tests -v` — 500 tests passed, 1 skipped, 53.474 s.
- `openspec validate clarify-narvan-page-owned-signals --type change --strict --no-interactive` — valid.
- `openspec archive clarify-narvan-page-owned-signals --yes` — synchronized two modified requirements and archived this change.
- `openspec validate --specs --strict --no-interactive` — 29 canonical specs passed, 0 failed.
- `git diff --check` — clean.

The source-shaped regressions cover page ownership, raw and rendered calendar interpretation, conflicting dates, action sanitization, map-icon control, reviewed city/mode, Vietnam ordered stays, and preserved noncurrent status. No shared catalog, search projection, deployed service or Mini App was changed. Enabling Narvan would require a separate source qualification and `$agc-front` rollout; it cannot be inferred from these two details.

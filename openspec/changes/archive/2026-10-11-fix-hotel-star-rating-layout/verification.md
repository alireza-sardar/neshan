# Hotel rating UI verification — 2026-10-11

## Reproduction and correction

Before screenshots show an English hotel's star separated from its Persian count by the hotel name. The cause was concatenated RTL text containing Latin names, Persian digits and neutral star/separator characters.

Cards and hotel detail headings now share a safe DOM label renderer. Names are direction-isolated `bdi` text. The Persian count and decorative SVG star form an isolated, nonwrapping inline flex group with consistent alignment and an accessible Persian `N ستاره` label. The star has light/dark colors matching the app's existing rating palette. Source hotel names/counts, card limits and offer associations remain unchanged.

## Checks

- `.venv/bin/python scripts/check_telegram_hotel_stars_ui.py --before`: captured the original card/detail rendering against compact saved Kusadasi data (10 hotels) and mixed-name fixtures.
- `.venv/bin/python scripts/check_telegram_hotel_stars_ui.py`: passed. Geometry confirms count-then-star visual order, positive bounded spacing, aligned centers and Persian digits at 320/390/1280px in light/dark themes. English, Persian, mixed and long unbroken names wrap without horizontal overflow. Missing stars are omitted; zero/fractional values and accessible labels are retained. Names remain exact. Zero page errors and zero Maps quota used.
- Before/after card and hotel screenshots were visually reviewed, including the 320px light/dark fixtures. Evidence: `var/health/telegram-tours/hotel-stars/`, including `before-cards.png`, `after-cards.png`, `before-mixed.png`, `after-mixed-320-light.png`, `after-mixed-320-dark.png`, and `after-verification.json`.
- `.venv/bin/python scripts/check_telegram_tour_empty_fields.py`: passed, preserving missing-field handling, known zero/false values and complete route arrows.
- `.venv/bin/python scripts/check_telegram_tour_date_duration_ui.py`: passed, preserving the corrected date labels, single duration summary and all saved hotel/offer choices.
- `openspec validate fix-hotel-star-rating-layout --strict`: passed. Proposal, design, requirement scenarios, tasks and implementation reviewed for consistency.

## Publication and limits

The running app returned both changed assets with HTTP 200 and `Cache-Control: no-cache`; bytes exactly match local JS/CSS. Service PID remained 1299556. No restart, crawl, catalog change or operator-browser interaction was performed. [publication.json](publication.json) records both checksums.

Already open pages need reload/reopen. Browser verification used an isolated local Chrome instance with the actual app assets; native Telegram webviews were not separately exercised.

## Workflow completion

Normal validated archive synchronized the added hotel rating requirement and all three scenarios. `openspec validate --specs --strict`: all 25 canonical capability specs passed, zero failures.

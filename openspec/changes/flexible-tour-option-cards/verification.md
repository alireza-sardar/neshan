## Verification

Verified on 2026-10-18 in the isolated `alibaba-crawler` worktree. No production catalog, service, environment file or operator-owned Chrome tab was changed.

### Projection and real-data coverage

- Private catalog rebuild: `ALIBABA_TOURS_ENABLED=1 ... scripts/rebuild_tour_search.py --catalog var/alibaba/preview-catalog-family.sqlite3` rebuilt 3,572 products and indexed 47,935 owned offer rows; Tahagasht, Dalahoo and Alibaba all reported `ready` on `offer-search-11`.
- Rebuild resources: 70.46 s wall, 66.08 s user CPU, 3.52 s system CPU, 166,268 KiB peak RSS.
- Alibaba search now returns 48 sellable cards. The Isfahan→Kish cohort returns two cards by stay length: 3 nights has 587 matching offers, 9 dates and 79 hotels; 4 nights has 506 offers, 7 dates and 79 hotels. The evidence rows remain independently stored.
- The largest measured Istanbul card (5 nights) contains 19,285 matching offers, 28 dates and 778 hotels. Three options requests took 2,136 / 2,608 / 4,038 ms (2,608 ms median); the selected nearest date had 492 hotels, the page returned 20, and the response was 108,581 bytes. The measuring process peaked at 74,612 KiB RSS.
- Default top 20: 9 Tahagasht, 7 Dalahoo, 4 Alibaba. Istanbul top 20: 18 Tahagasht, 2 Alibaba. No cross-agency grouping occurs.

### Automated checks

- Focused Python suite for unified v2, agency previews and Alibaba: 93 tests passed. The first invocation intentionally demonstrated that setting the preview enablement environment globally changes tests which assert Alibaba is default-off; the authoritative rerun used the normal environment and passed.
- `node tests/unified_tours_ui.test.cjs`: passed.
- Baseline: `.venv/bin/python -m unittest discover -s tests -v`: 573 passed, 1 attached-CDP unit skipped by its documented opt-in; 47.362 s test time, 49.16 s wall, 408,736 KiB peak RSS.
- `openspec validate flexible-tour-option-cards --strict`: passed.
- `openspec validate --specs --strict`: passed after the final implementation.

### Attached-browser preview

The owned parked CDP context opened `http://127.0.0.1:8798/#tours` at 390 px in light and dark and at 320 px in light. The check made 60 v2 API observations with zero HTTP failures, preserved every pre-existing operator tab, and confirmed no page-level horizontal overflow. It covered Alibaba Istanbul and Isfahan→Kish cards, date-first selection, hotel-first selection, 20-row lazy hotel pages, exact offer summary/sticky CTA, Alibaba group tours, Tahagasht shared cards, filters, places and mixed ranking. The checker used 0.58 Python CPU seconds and 49,176 KiB peak RSS over 50.30 s wall; server query work is measured separately above.

Screenshots and the sanitized check report are under ignored private evidence path `var/health/alibaba-front/`, including `isfahan-kish-card-390-{light,dark}.png`, `option-date-strip-390-{light,dark}.png`, `option-hotel-list-390-{light,dark}.png`, `option-hotel-first-390-{light,dark}.png`, `option-offer-summary-390-{light,dark}.png`, `alibaba-istanbul-card-390-{light,dark}.png`, `tahagasht-shared-card-390-{light,dark}.png`, `group-detail-390-{light,dark}.png`, `mixed-agencies-390-{light,dark}.png`, `istanbul-top20-390-{light,dark}.png`, `isfahan-kish-card-320-light.png` and `option-hotel-list-320-light.png`.

### Limits

This is a private preview of the current bounded Alibaba archive, not a production deployment or exhaustive statement about all source inventory. Alibaba remains default-off. The 256 KiB response ceiling and 20-row page bound passed; the largest-card endpoint remains CPU-heavy at a 2.6 s measured median and should be watched if production catalog volume grows. The active change remains unarchived until owner/controller approval.

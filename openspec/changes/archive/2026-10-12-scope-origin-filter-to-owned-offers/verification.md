# Verification — 2026-10-12

## Defect and current catalog
Original new regressions ran 8 tests: 7 failures and the Tahagasht single-origin regression passed before the implementation. The original Hipersia synthetic source product `123` incorrectly returned its Tabriz-owned USD 2,000 bus/nine-night offer for Tehran; the patched shared offer and Mini App paths return no such match. This test uses a public synthetic DOM and a TEST-ONLY current gate override, without changing Hipersia publication eligibility.

`.venv/bin/python scripts/audit_tour_origins.py`: 472 saved Tahagasht bundles, zero saved multi-origin products; 205 current eligible bundles, zero multi-origin current products and zero offer-owned origins among current bundles. The defect is latent for the current Tahagasht catalog, not a demonstrated real Tahagasht wrong match. Source-specific normalization currently represents its origins at product level. This is a saved-catalog audit, not an exhaustive live inventory audit.

Audit uses read-only product/offer/departure projections one product at a time, no raw source history, no upstream requests. Final run: 0.216 seconds elapsed, 0.216 seconds process CPU, `/proc/self/status` VmHWM 50,748 KiB (49.56 MiB). No production collection runtime changed or crawler performance benchmark was performed.

## Automated checks
- `.venv/bin/python -m unittest tests.test_offer_origin_filters tests.test_telegram_tours tests.test_travel_catalog tests.test_hipersia_filters -v`: **58 passed**, 1.310 seconds. Includes 10 independent ownership regressions: Hipersia synthetic groups, single-origin Tahagasht, originless/country-only fallback, exact aliases, missing product origin metadata, code/alias-only facets, inactive origins, bounds/sorting, references, unknown and explicit-all schedules.
- `.venv/bin/python -m unittest discover -s tests -v`: **292 run, 291 passed, 1 skipped**, 35.783 seconds. Existing `test_actual_browser_parser` skips without `TAHAGASHT_TEST_CDP`; the separate attached-CDP check below passed and is not represented as that skipped test.
- `git diff --check`: passed.
- `openspec validate scope-origin-filter-to-owned-offers --type change --strict --no-interactive`: passed.

## Attached Chrome observations and UI
`.venv/bin/python scripts/check_telegram_offer_origins_ui.py`: passed through existing loopback CDP 9339 with BrowserLane. One owned anonymous context, one public source navigation, 30-second operation timeouts, concurrency one; operator tabs preserved. No operator cookies, headers, credentials or user data read; only synthetic app identity used. No production API call, service restart or deploy.

Public `https://www.tahagasht.com/tours/inboard-tours`: 24 native package cards; explicit card metadata and booking buttons identify THR, TBZ, IFN, SYZ, MHD. Source origin button TBZ leaves three visible cards. Document `/tours/inboard-tours` and background `/web_api/config.php`, `/inc/templates/calendar.input.php`, `/web_api/predefined_airports.php` responses were HTTP 200. The origin selection filters native cards by their source ownership; no booking/date query was submitted. Network evidence retains only paths/status, no query parameters or bodies. This scoped observation supports origin semantics only, not availability or source-wide coverage.

Isolated Mini App with synthetic two-origin normalized product at widths 390 and 1280: Tehran card shows only USD 100, its hotel and specified date; detail excludes Tabriz-owned offer/hotel/transport/departure. Tehran + bus + nine nights returns zero; switching to Tabriz returns only USD 300. Exact source matching and price math retained. No JS errors or dialog horizontal overflow. Screenshots visually inspected: Tehran and Tabriz cards, phone detail. Evidence in ignored `var/health/offer-origin-filter/`: source.json, catalog-audit.json, ui.json, origin-card-390.png, tabriz-card-390.png, origin-detail-390.png, origin-detail-1280.png.

Final UI check: 8.231 seconds elapsed, 0.296 seconds process CPU, VmHWM 76,612 KiB (74.82 MiB), measured by process clocks and `/proc/self/status`; excludes shared Chrome and Playwright driver. The background response count is four document/XHR responses, not a count of all image/font/widget requests. No recurring browser collection was introduced.

## Contracts and delivery
Agency-neutral shared resolver respects an identified offer origin before product alternatives, preserves the exact Mini App matcher and existing catalog matcher. Prices/bounds/sorting use selected offers; origin facets exclude inactive owned offers. Origin-filtered detail retains other filter alternatives only within that origin and prunes referenced entities. Unknown departure applicability cannot borrow another choice's schedule; explicit all scope remains applicable. Live quote requests still have their separate explicit origin selection contract. API field shapes, eligibility, source extraction and price calculations unchanged.

`openspec archive scope-origin-filter-to-owned-offers --yes` completed with four modified requirements. `openspec validate --specs --strict --no-interactive`: **26 passed, zero failed**. Normal validated archive synchronized three existing capabilities (`telegram-tour-browser`, `tour-catalog`, `tour-query-pricing`). Only own shared Python modules, two verification scripts, independent test module and OpenSpec artifacts/specs are committed by explicit path. Worker_2 committed its Hipersia work separately during this task; none of its paths was edited or staged here.

Deployment is pending controller authorization as ordered; no push/deploy/restart. Existing controller command: `.venv/bin/python scripts/deploy_telegram_tours.py --max-wait 2400`.

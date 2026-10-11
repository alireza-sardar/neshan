# Verification — 2026-10-11

## Delivered behavior

Shared text rendering preserves source text while isolating Latin phrases, URLs, email addresses and numeric expressions in LTR runs within RTL text. Hotel introductions, list entries and price context use it. Ordered itineraries retain source order; ordered and unordered lists use RTL alignment. Source text is inserted as text nodes, never interpreted as HTML.

Price options identify the associated hotel(s), meal plan and stay nights. Rows retain original labels and explain room occupancy, bed/age conditions and per-person/per-room basis when evidenced. Explicitly unpriced rows request agency quotation. Advertisements without a hotel association have a separate explanation and source link. Entirely unknown placeholder offers do not create an empty price panel.

## Database audit and installation

The saved Kusadasi product `tahagasht:tour:ca3b5df0572b7a00248e6987b49f` has ten hotel-bound detail offers, each with six traveler/room rate rows, plus three unbound category advertisements. The existing association chain was correct: price line → offer → accommodation stay → hotel. Global orphan hotel-reference count was zero. No source price or hotel association required correction.

Installed the additive SQLite view `offer_rate_context` on the existing catalog. Catalog initialization also creates the view for new/imported databases. It exposes original labels, room/bed/basis fields, hotel/stay context, source URL/observation fields and original price component JSON. Multi-stay offers produce one context row per stay; these rows must not be summed as separate charges. The view includes stored products regardless of app eligibility and is not an availability filter.

[database-verification.json](database-verification.json) records the live mappings and unchanged before/after fingerprints for 472 products, 1,331 offers, 3,337 price lines, 1,268 accommodation options and 1,268 hotels, plus source/history metadata for 1,195 sources and 4,740 bundle versions. The installation performed only view DDL; no bundle reimport or normalized data rewrite. Raw blobs were not loaded or independently rehashed.

## Meaningful verification

All commands passed using the project virtual environment:

```sh
.venv/bin/python -m unittest tests.test_offer_rate_context tests.test_travel_catalog tests.test_telegram_tours -q
.venv/bin/python scripts/check_telegram_rtl_rates_ui.py
.venv/bin/python scripts/check_telegram_tour_empty_fields.py
.venv/bin/python scripts/check_telegram_tour_date_duration_ui.py
.venv/bin/python scripts/check_telegram_hotel_stars_ui.py
.venv/bin/python scripts/check_telegram_ui.py
```

The backend run passed 38 tests. The new view integration test covers distinct hotels, unbound advertisements, ordered multiple stays, original components and additive reinstallation preserving the stored bundle/history count. Existing catalog and tour API contracts pass.

The new browser check covers ten actual saved hotel offers and three saved unbound advertisements, explicit unpriced rows, original-source access, different room/traveler contexts, and a fixture with per-room pricing. Mixed-text fixtures include `Standard Room 2 Adults`, `USD 100`, dates, comma/slash-separated prices, signed numbers, percentages, URLs, email addresses and literal HTML-looking text. Text content and itinerary order remain exact; markup is not executed. RTL list directions, numeric character order and absence of horizontal overflow were checked at 320, 390 and 1,280 pixels in light/dark themes. No console errors or Maps quota use.

Browser evidence is in `var/health/telegram-tours/rtl-rates/verification.json`. Screenshots visually reviewed: `saved-rate.png`, `mixed-rate.png`, `rate-320.png`, `intro-320-light.png`, `intro-320-dark.png`, `unordered-list.png` and `ordered-list.png` in the same directory. Existing browser checks cover empty/filler offers, date/duration display, hotel-star ordering and Maps/Telegram UI regression behavior.

## Publication and documentation

Updated `docs/TELEGRAM_MINIAPP.md` with price interpretation, bidi behavior, the database view and verification commands. [publication.json](publication.json) confirms HTTP 200 and `no-cache` for all four changed JS/CSS assets, with response bytes equal to the final files. Service PID remained 1299556; no restart was needed. Reopening the app loads the changed assets.

Checks used isolated local applications and an isolated headless browser, preserving the operator browser/CDP lane, user jobs and credentials. The actual Telegram native WebView was not separately exercised. Saved rates establish data association and presentation, not newly verified live inventory or a final booking quote. No new crawl was performed for this change.

## OpenSpec completion

Planning artifacts and capability deltas preceded dependent implementation. Completed tasks and strict change validation are recorded before normal synchronized archive; canonical validation follows archive.

Completed: `openspec validate clarify-tour-rates-and-rtl-text --type change --strict --no-interactive` passed; normal `openspec archive clarify-tour-rates-and-rtl-text --yes` synchronized four added requirements across the three existing capabilities and archived the completed change here. `openspec validate --specs --strict --no-interactive` passed all 25 canonical specifications, with zero failures. `openspec list` reported no active changes.

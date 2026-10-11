# Verification — 2026-10-11

## Attached-browser source audit

Used the operator's existing loopback Chrome CDP endpoint on port 9339, taking the shared browser lane and creating/closing only owned audit tabs. Pre-existing tabs were preserved; no browser restart, booking, login, account action or challenge solving occurred.

Checked these public pages:

- https://www.tahagasht.com/tours/item/kusadasi-iran-air-tour-6n
- https://www.tahagasht.com/tours/kusadasi-tour
- https://www.tahagasht.com/tours/turkey-tour
- https://www.tahagasht.com/tours/outboard-tours

All returned HTTP 200. On outbound tours, used the observed native `نمایش بیشتر` button and verified that the target card became visible. The three category pages all show the same package at `شروع قیمت از 69,090,000` with `.value .icon-toman`; none names a specific hotel. The amount happens to match MELIKE's double-room rate, but that is not an explicit hotel binding and no such association was inferred.

The detail page contains ten hotels and fifty price rows (five per hotel). Every hotel name, star count, meal plan, six-night stay, original rate label, amount and unit matches the stored projection. The ten additional normalized infant rows are supported by the shared policy `کودک زیر 2 سال 4/990/000 تومان`. Explicit `--` child-with-bed rates remain unpriced rather than becoming zero.

Evidence: `var/health/tahagasht-rates-cdp/source-observations.json`, `comparison.json` (zero mismatches) and `category-unit-evidence.json` (all three visible cards, unit evidence, matching archived price blocks and native outbound expansion). Saved matching captures are versions 5533, 5505 and 6362. Later captures contained empty native-upcoming results, so the matching earlier captures were selected explicitly; no unsupported unit was borrowed from an empty capture.

The initial source detail and Kusadasi category screenshots were visually reviewed. Later attached-browser screenshots were blank despite readable rendered DOM and are not claimed as visual evidence. Category facts above are supported by CDP DOM observations and native expansion. App screenshots are independent and rendered correctly.

## Fix and saved correction

Shared listing extraction now captures original label/display/amount, explicit unit and unit evidence. Missing/conflicting units remain unknown. Normalization version `tahagasht-1.9` preserves starting-price semantics, original labels, category title and actual category source link using existing public offer fields. Private raw/extra attributes remain excluded from the app. No domain-schema extension or service restart is required.

Only three Kusadasi membership projections and their one listing projection were re-extracted from existing matching public HTML. Original amount/display/label fields were checked before correction; explicit icon evidence references the saved capture version. Only this product was re-normalized through the standard provider/catalog transaction. Future live collection uses the same shared corrected extractor.

[data-correction.json](data-correction.json) records preserved fingerprints for 471 other products and metadata of 7,427 raw capture versions. Raw capture blobs were not rewritten. All sixty hotel rate values, hotel/accommodation facts, offer times, availability and original listing-check time remain unchanged. [predecessor-comparison.json](predecessor-comparison.json) additionally compares the new bundle with its immutable predecessor and records the original text-only/ambiguous advertisements.

The first correction added one immutable version (history 4,740 → 4,741). Its initial preservation check included source hashes, which correctly changed when reconstructed evidence changed. The check was refined to compare monetary facts separately from provenance; the immutable predecessor confirms all monetary/hotel values are unchanged. The recorded rerun is idempotent and added zero further versions. New extraction/source hashes are retained alongside previous source evidence in immutable history.

Each corrected advertisement has amount `690900000` IRR, original amount `69,090,000` تومان, conversion factor `10`, price kind `from`, unknown traveler basis and no hotel binding. The app displays `شروع قیمت از: ۶۹٬۰۹۰٬۰۰۰ تومان`, original category/price-label facts and the correct category link, and explains that category advertisements can repeat the same package.

## Tests and app verification

Passed:

```sh
.venv/bin/python -m unittest tests.test_tahagasht_card_prices tests.test_travel_catalog tests.test_telegram_tours -q
.venv/bin/python scripts/check_telegram_rtl_rates_ui.py
.venv/bin/python scripts/check_telegram_tour_empty_fields.py
openspec validate fix-tahagasht-card-price-context --type change --strict --no-interactive
```

39 backend/browser-parser tests passed, covering icon and textual units, absent/conflicting units, explicit zero, starting-price normalization, unknown traveler/hotel context, safe public serialization, current eligibility, associated rates and database/WAL cache invalidation. Parser fixtures use an isolated headless browser, not operator tabs.

App checks use actual static assets with compact saved Kusadasi data and isolated authenticated API fixtures. All ten hotel offers and three corrected advertisements remain visible with exact category links. Mobile advertisement context, amount and currency are readable at 320 pixels. Mixed Persian/English/numeric text, literal-markup safety, original text, meaningful unpriced rows and no overflow at 320/390/1,280 pixels in light/dark themes pass. No console errors or Maps quota use. Visually reviewed `advertisement-kusadasi-tour.png` and hotel/rate screenshots under `var/health/telegram-tours/rtl-rates/`.

## Publication and limits

Updated `docs/TELEGRAM_MINIAPP.md`. [publication.json](publication.json) confirms final assets served HTTP 200 with `no-cache` and bytes equal to disk; service PID remained 1299556. Existing catalog cache invalidation and existing public fields consume the updated bundle without restarting the service. A fresh authenticated request exercises cache invalidation in tests; deployment credentials were not read to manufacture a live user session.

Reopen the app to load changed static assets. Native Telegram WebView was not separately exercised. This audit covers one package and its three category occurrences, not every Tahagasht package. Published amounts remain indicative; this is not confirmation of booking inventory or final agency quotes.

## OpenSpec completion

Proposal, design, three capability deltas and tasks preceded implementation. Strict change validation passed. Normal synchronized archive and strict canonical validation complete the workflow.

Completed normal archive as `2026-10-11-fix-tahagasht-card-price-context`, synchronizing three added requirements across the existing capabilities. Strict canonical validation passed all 25 specifications with zero failures.

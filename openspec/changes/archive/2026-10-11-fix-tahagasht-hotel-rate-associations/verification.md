# Verification — 2026-10-11

## Delivered

Python/offline and browser compatibility extractors retain the source price-card ordinal and every ordered hotel member with its own city, stars, meal label, links and images. All currency components retain card context. ENTITY_VERSION is 7; normalizer is `tahagasht-1.11`. One accommodation choice represents each complete combination; repeated hotel names do not merge combinations. Unknown, conflicting or incomplete card references remain unbound. Missing individual meals are not filled from concatenated card attributes. Exact source city aliases apply to individual members.

The app rate heading names every hotel with arrows and individual star labels. Its ordered context lists each hotel's own city and meals. Published category advertisements without a hotel association remain separate. Dates, availability freshness, source money conversion and live quotation contracts are preserved.

## Source observation and parity

Playwright attached to existing operator Chrome at loopback CDP 9339 under BrowserLane. One owned page was reused/closed; original tabs and profile were preserved. Observed source HTML documents returned 200 and their rendered price cards supplied the following facts:

| Detail page | Price cards | Hotel members | Traveler price rows |
| --- | ---: | ---: | ---: |
| [Phuket–Pattaya](https://www.tahagasht.com/tours/item/phuket-pattaya-mahan-7night) | 14 | 28 | 70 |
| [Kusadasi](https://www.tahagasht.com/tours/item/kusadasi-iran-air-tour-6n) | 10 | 10 | 50 |
| [Phuket–Pattaya–Bangkok](https://www.tahagasht.com/tours/item/phuket-pattaya-bangkok-mahan-9n) | 8 | 24 | 40 |

The two/three-city `.rightM` hotel rows have individual h6/city/star/meal facts and share the adjacent five price rows. The single-hotel theme uses card attributes and an explicit six-night label. The first Phuket–Pattaya card pairs ROYAL PARADISE with CENTARA PATTAYA, both four stars and BB; adult double rate is **246,690,000 toman**. Hidden `priceTwoBed=246687430` is a sorting value and was not substituted. DUANGJITT repeats with different Pattaya hotels and separate rates.

Three anonymous HTML GETs through the existing pooled HTTP client (one connection, max requests 3, 8 MB response bound, no retries) confirmed that these facts are server-rendered. Response bytes: 1,052,691; HTTP elapsed 3.433 s; complete probe wall 3.717 s; Python CPU 0.624 s. Python hotel/price output equalled native browser DOMParser compatibility output for each whole document, and hotel attributes/prices equalled the independently captured rendered cards. No dated-search endpoint is necessary to repair this static association; dated inventory was not queried.

Private captures/reports: `var/health/tahagasht-hotel-rates/`. Scoped public fixtures are documented in `tests/fixtures/tahagasht/README.md`.

## Saved-data repair and resource observations

The first invocation of the generic version replay also traversed magazine pages. It was interrupted (exit 130) after 1,129 non-tour derived records had been re-extracted; committed per-page checkpoints were retained. The completed repair explicitly selected pending tour detail pages, processing one page at a time. No raw source history was removed and no network requests were made by either replay.

| Completed phase | Workload | Wall | Python CPU | Process VmHWM |
| --- | --- | ---: | ---: | ---: |
| Scoped entity extraction | 312 tour detail pages | 17.397 s | 15.988 s | 117,664 KiB |
| Shared checkpoint normalization/import | 472 archived Tahagasht references, 472 saved, 0 failures | 62.856 s | 59.753 s | 137,032 KiB |

Measured Linux `/proc/self/status` VmHWM for this repair process; normalization used one worker and incremental catalog writes. These are process high-water measurements, not an isolated provider allocation delta. Browser/app memory and CPU were not measured. The earlier source probe's `getrusage().ru_maxrss` was unsuitable for reliable memory attribution because it may retain an inherited exec-wrapper high water; its report marks that reading unreliable. No deployment restart was performed.

A saved-catalog audit checked **133 priced detail pages, including all nine archived multi-hotel pages, 555 price cards and 2,775 traveler rows**. Every recognized card's ordered hotel combination had a bound offer, and its original traveler labels, displayed amount strings and units matched the derived source rows. This checks the saved archive, not every page on the live website. Full catalog verification passed for 472 bundles: SQLite integrity, foreign keys, model validation, projection identities, source/history checksums and search rows.

## Deployed API and UI

Authenticated public HTTPS detail returned 200 for `tahagasht:tour:72fdeab2262ab77211b53651a251`. It contained 14 bound accommodation combinations and 70 associated price rows, plus four explicitly unbound category advertisements. First combination and canonical double price matched the source (2,466,900,000 IRR = 246,690,000 toman).

Actual deployed UI was opened through attached Chrome using an owned isolated context and test session; no booking/search quote was submitted. All 14 rate headings named the combination with arrows. The first table had its five traveler rows. No page/dialog overflow at 320, 390 or 1280 px and no page errors. Screenshots retained privately. Original operator tabs remained open. `systemctl --user is-active neshan-telegram.service` returned `active`; static UI assets and database/WAL invalidation exposed the repair without restarting services.

## Automated checks

- `.venv/bin/python -m unittest tests.test_tahagasht_hotel_groups tests.test_travel_catalog tests.test_tahagasht_quotes tests.test_telegram_tours tests.test_tahagasht_availability tests.test_travel_crawlers -q`: **71 passed**.
- New regression cases cover repeated alternatives, two/three cities, exact displayed values versus hidden values, single-hotel compatibility, mixed currencies, unknown card identity, incomplete/partial member lists and missing member meal labels.
- `node --check telegram_web/assets/tours.js`: passed.
- Python compilation of the affected Tahagasht modules: passed.
- Strict change validation passed before implementation and after completed artifacts; final archive/canonical validation recorded below.

## Scope and limits

Live source inspection covered three representative layouts. Saved data association/fidelity checks covered the 133 archived priced detail pages. Neither is a fresh exhaustive inventory audit or a confirmation of date-specific availability. Per-hotel nights stay unknown when the member block does not state them. Source advertised rates retain their existing confirmation requirements. Unrelated Hipersia worktree edits were preserved.

## Finalization

`openspec validate fix-tahagasht-hotel-rate-associations --type change --strict --no-interactive` passed. Normal `openspec archive fix-tahagasht-hotel-rate-associations --yes` synchronized the two additions and complete UI requirement modification, then preserved the artifacts at `openspec/changes/archive/2026-10-11-fix-tahagasht-hotel-rate-associations/`. `openspec validate --specs --strict --no-interactive`: **26 passed, 0 failed**. `git diff --check` passed. Unrelated active Hipersia changes were not included in this delivery.

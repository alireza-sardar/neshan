# Verification: Narvan qualification correction

Date: 2026-10-17. Private acceptance only. Narvan remains Tours-disabled; the shared catalog and running services were not changed.

## Source observation and scope

Attached Playwright to the existing operator Chrome over loopback CDP `127.0.0.1:9339`. Inspected the rendered domestic Telegram-registration product, same-product cart tour, and Japan, Russia and Ethiopia detail pages, including authored first-day routes, CTA ownership, stock/capacity, price and footer registration declarations. Used only an owned temporary context/page; operator tabs/profile were preserved. No registration or cart action was submitted. The observed page loads used same-host document/static GET requests; no relevant detail API was observed within this scope. We do not infer that no API exists elsewhere.

The first bounded private acceptance collection refreshed both aggregate listings and 29 selected details: **31 HTTP requests**, 14,185,654 response bytes, **24.6 s elapsed**, **2.761 s process CPU**, **100,520 kB VmHWM**, peak active requests **1**, and 0.8 s minimum pacing. Budget: 40 requests / 180 s, 2 MiB per response. Three later three-request targeted checks of the cart-CTA edge added **9 collection requests**; each stayed within the same per-run bounds. Roughly five additional anonymous source-document GETs were diagnostic, outside those collection-run metrics. No full sitemap or category inventory ran. Paths: `var/narvan-dev/qualification-20261017/archive.sqlite3` and `catalog.sqlite3` (private, untracked). CPU/RSS measure only the collection process, excluding Chrome.

## Rejection funnel

The controller's earlier 2026-10-14 scratch finding was 267 captures, 231 past-date and 176 sold-out classifications (overlapping), **30 listed future unsold candidates**, **0 current**. The old reasons among that cohort included `inquiry_only_no_verified_booking` 29, unconditional `international_reservation_state_unverified` 17, `unknown_exact_origin` 17, `needs_semantic_review` 17 and `unknown_charge_basis` 13. Those are controller baseline figures, not reproduced at the later date. A read-only check of the available older archive at 2026-10-17 found 268 independent captures and **29** still-listed future unsold candidates: one former future cycling departure had become past. The fresh scoped recapture normalized those **29**: **26 current**, **3 noncurrent**. The only remaining rejection reasons were `unknown_exact_origin` **2** and `missing_international_package_rate` **1**. Reasons are per-product; no blanket international exclusion remains. The 26 include 25 declared Telegram-registration offers and one same-product cart offer. Explicit sold-out, past, stale and disabled checks remain active. This bounded cohort is not an exhaustive live-site census.

| Tour | Start (ISO) | Published price text | Booking/availability label |
| --- | --- | --- | --- |
| تور کردستان و هورامانات | 2026-10-20 | ۱۸,۷۰۰,۰۰۰ تومان | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| ترکینگ خلخال به اسالم | 2026-10-21 | ۱۲,۰۰۰,۰۰۰ تومان | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| بازدید از باغ گیاه‌شناسی ملی ایران | 2026-10-23 | ۵۰۰,۰۰۰ تومان | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| تور جنگل الیمستان | 2026-10-23 | ۲,۷۰۰,۰۰۰ تومان | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| ترکینگ سوها به لاتون | 2026-10-28 | ۱۱,۵۰۰,۰۰۰ تومان | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| ترکینگ پجبن تا اسپرس | 2026-10-29 | ۱۱,۳۰۰,۰۰۰ تومان | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| ترکینگ کلاردشت به متل‌قو | 2026-10-29 | ۶,۰۰۰,۰۰۰ تومان | نیاز به تأیید ظرفیت (سبد خرید همان تور) |
| صعود قله کوبری (۳۵۸۶ متر) | 2026-10-30 | ۴,۵۰۰,۰۰۰ تومان | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| ترکینگ کویری جندق تا انارک | 2026-11-03 | ۲۲,۷۰۰,۰۰۰ تومان | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| شیراز | 2026-11-03 | ۱۸,۷۰۰,۰۰۰ تومان | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| ترکینگ خلخال به اسالم | 2026-11-04 | ۱۲,۰۰۰,۰۰۰ تومان | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| ترکینگ زندانه به ارده | 2026-11-04 | ۱۱,۷۰۰,۰۰۰ تومان | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| تور لوکس ژاپن پاییزی | 2026-11-13 | هزینه تور 3850 دلار + هزینه پرواز | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| تور شفق قطبی روسیه و شمالگان | 2026-12-18 | هزینه تور 2250 دلار + هزینه ویزا + هزینه پرواز | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| تور شفق قطبی روسیه و شمالگان ویژه کریسمس 2027 | 2026-12-31 | هزینه تور 2250 دلار + هزینه ویزا + هزینه پرواز | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| تور شفق قطبی روسیه و شمالگان ویژه کریسمس 2027 | 2027-01-08 | هزینه تور 2250 دلار + هزینه ویزا + هزینه پرواز | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| تور شفق قطبی روسیه و شمالگان | 2027-01-22 | هزینه تور 2250 دلار + هزینه ویزا + هزینه پرواز | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| تور برزیل ویژه کارناوال | 2027-01-29 | هزینه تور 3450 دلار + ویزا + پرواز | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| تور شفق قطبی روسیه و شمالگان | 2027-02-02 | هزینه تور 2250 دلار + هزینه ویزا + هزینه پرواز | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| تور اتیوپی، سفر به سرزمین حبشه | 2027-02-03 | هزینه تور 1990 دلار + ویزا + پرواز | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| تور شفق قطبی روسیه و شمالگان | 2027-02-09 | هزینه تور 2250 دلار + هزینه ویزا + هزینه پرواز | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| تور شفق قطبی روسیه و شمالگان | 2027-02-16 | هزینه تور 2250 دلار + هزینه ویزا + هزینه پرواز | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| تور شفق قطبی روسیه و شمالگان | 2027-02-23 | هزینه تور 2250 دلار + هزینه ویزا + هزینه پرواز | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| تور پرو و ماچوپیچو | 2027-03-19 | هزینه تور 2850 دلار + پروازها + ویزاها | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| تور کنیا | 2027-06-25 | هزینه تور 1900 دلار + ویزا + پرواز | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |
| تور قرقیزستان و قزاقستان | 2027-08-06 | هزینه تور ۱۵۵۰ دلار + ویزا + پرواز | ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت |

The international USD figures above are **package bases with separate flight/visa charges** as stated, not final totals or converted IRR/person prices. Domestic amounts with an unstated traveler unit remain indicative and noncomparable; the cart-enabled Kalardasht amount has source-backed per-person semantics.

### Still noncurrent

| Tour | Start (ISO) | Source gap / reason |
| --- | --- | --- |
| تور لوکس و کامل ویتنام | 2026-11-22 | Exact outbound origin is unstated; a return destination or connection cannot fill it (`unknown_exact_origin`). |
| تور هند و کشمیر | 2027-08-11 | Exact outbound origin is unstated; a return destination or connection cannot fill it (`unknown_exact_origin`). |
| تور نروژ، ایسلند و پاریس | 2027-09-07 | Base package rate says it will be announced later (`missing_international_package_rate`). |

## Verification

- `.venv/bin/python -m unittest tests.test_narvan tests.test_dalahoo_qualification tests.test_unified_tours_v2 tests.test_tours_v2_followup tests.test_tours_v2_contract_gaps -q`: **95 passed**, including a two-stops-in-one-sentence source-order regression.
- `.venv/bin/python -m unittest discover -s tests -v`: **510 run: 509 passed, 1 skipped**, 35.699 s. The skip is pre-existing; log `/tmp/narvan-baseline-final-20261017.log`.
- `node --check telegram_web/assets/unified-tours.js`: passed. `node --test tests/unified_tours_ui.test.cjs`: **1 passed**.
- The final private `normalize --force-normalize` run on 29 cached details: **29 saved, 0 failed, 0 HTTP requests, 0 bytes**, 0.745 s elapsed, 0.553 s process CPU, 65,816 kB VmHWM. The test additionally forbids `Client.get` in archive-only mode, including older complete captures. All 29 remained valid; current/rejected stayed 26/3 and current tours had 1–16 ordered stops and nonempty origin evidence.
- Project-skill relative-link validation for `agc`, `agc-init` and `agc-front`: **zero broken links**.
- `openspec validate relax-narvan-qualification-evidence --type change --strict --no-interactive`: passed. `openspec archive relax-narvan-qualification-evidence --yes`: synchronized five capabilities and archived the completed change. `openspec validate --specs --strict --no-interactive`: **29 passed, 0 failed**.
- `git diff --check`: passed after removing the archive tool's extra trailing blank line from the synchronized Narvan spec.

## Limits and rollout handoff

This run did not contact a booking channel or exercise checkout, so capacity is **unconfirmed**. Narvan remains `tours_enabled=False`; no shared-catalog import, browser UI preview or service restart occurred. The generic UI rendering is unit checked and awaits controller-approved private preview before enablement. Offer-search writer/reader both move to `offer-search-7`; any later deployment must ship both together and rebuild the v2 projection before enabling Narvan. The three excluded products require fresh authored origin/rate evidence, not a parser default.

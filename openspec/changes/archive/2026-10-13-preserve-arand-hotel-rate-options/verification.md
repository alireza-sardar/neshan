# Verification — Arand hotel and room-rate ownership

## Source observation (2026-10-13 UTC)

Attached Playwright to the existing operator Chrome at `127.0.0.1:9339`; used only a new agent-owned tab and closed it. The seven-page bounded scope was [9107](https://arandtour.com/tour.cfm?id=9107), [9203](https://arandtour.com/tour.cfm?id=9203), [9205](https://arandtour.com/tour.cfm?id=9205), and 9206–9209. No booking form was submitted. All seven navigations requested the detail HTML; the captured relevant same-origin requests showed no price API.

Each page had one `#tb_hotel` rate/stay group; 9203, 9207 and 9208 additionally had a labelled ECO `.tourtable` group. On 9203, primary double/single/extra-bed/child rates were USD 1550/2050/1500/1350 with Kingfisher (Nairobi, 2 nights), endeem mara resort (Masai Mara, 2), and blooming suites naivasha (Naivasha, 2). ECO double/single/extra-bed/child were USD 1295/1790/1250/1100 with kije place, rhino tourist camp and sweet lake resort; that table did not assign individual cities/nights. The source says airfare is about 205,000,000 toman and visa is 45 USD paid by the traveler. 9107 has one Oman group and an unavailable child cell («امکان ثبت نام نیست»), now retained as an unavailable source rate line with no amount. 9208 omits the visa from the top line but its authored `.some` section states the 45 USD passenger-paid Kenya visa.

The source-shaped fixture retains public labels and text only. Third-party hotel link targets, opaque tracking values and form inputs are absent from the fixture/extracted group data.

## Private recapture and catalog

The isolated worktree private `var/arand-preview/archive.sqlite3` and `catalog.sqlite3` were the only persistent data targets. One seven-URL `arand.cli crawl` pass used `--max-tours 7 --max-requests 24 --seconds 150 --delay .8 --force-refresh --force-normalize`. Result: **7 saved, 0 failed**, 12 HTTP requests, 1,033,791 response bytes, 11.11 seconds elapsed, 2.704 process CPU seconds, 73,984 kB `VmHWM`, peak 1 active request (pool limit 2). The later archive-only seven-URL normalization after the prose-visa correction used **0 HTTP requests** and saved all seven. A private `ARAND_TOURS_PREVIEW=1 scripts/rebuild_tour_search.py --catalog var/arand-preview/catalog.sqlite3` indexed 2,526 total offers and reported Tahagasht/Dalahoo/Arand ready. These counts describe this private snapshot only; they are not a fresh full-site crawl or deployed catalog audit.

All seven products remain current. Their 10 captured price groups became 10 offers, 10 accommodation options and 28 named hotel records. The Arand preview changed from **37 products / 37 offers** to **37 products / 40 offers**; three ECO alternatives explain the increase. All 10 offer bases are source USD double-room rates. All seven pages have separate IRR airfare estimates; Kenya pages have a separate 45 USD visa charge, including 9208 from the prose. None of the 28 hotels is a generic `هتل (city)` placeholder. For 9203 the v2 search returns ECO USD 1295 and 5-star USD 1550 with different hotel sets; its detail retains four category rate lines per option. No comparable IRR package total is emitted.

The preview registry flag matters during incremental normalization: a normalization process without `ARAND_TOURS_PREVIEW=1` still stores correct bundles but excludes Arand from `offer_search`. I observed that during the private run and restored the private index through the explicit flag-enabled rebuild; final normalization used the flag. The documented deploy order makes this explicit. No shared catalog or deployed service was modified.

## UI and tests

At `http://127.0.0.1:8791/#tours` using the private catalog, an owned Playwright/CDP tab at 390px opened 9203. Selecting ECO showed only kije place / rhino tourist camp / sweet lake resort and four ECO rates. Selecting the 5-star group showed only Kingfisher / endeem mara resort / blooming suites naivasha, their 2-night city rows, and USD 1550/2050/1500/1350 room rates. The separate cost line reads approximate airfare plus visa. Another owned tab opened 9107 and showed four rate rows, including the unavailable child category with no amount; its `۲~۴` range is bidi-isolated in RTL. Phone-width light and dark screenshots are under `var/arand-preview/hotel-rates-9203-*.png`; the Oman screenshot is `var/arand-preview/hotel-rates-9107-unavailable-isolated-390-light.png`. No horizontal overflow was observed. Only the agent-owned tabs were closed; one later check observed that a pre-existing tab had closed concurrently, without action by this task.

- `.venv/bin/python -m unittest tests.test_arand_provider tests.test_arand_tours_preview -v`: **22 passed** (final focused run).
- `node tests/unified_tours_ui.test.cjs`: **passed**.
- `.venv/bin/python -m unittest discover -s tests -v`: **460 run, OK, 1 skipped**, 46.055 seconds (final run).
- `openspec validate preserve-arand-hotel-rate-options --type change --strict --no-interactive`: **valid**.
- Private benchmark, 30 samples: search HTTP p95 **72.137 ms**, meta HTTP p95 **6.962 ms**; cold search p95 **207.656 ms**, cold meta **152.048 ms**; process peak RSS **102,608 kB**, CPU **3.720 s**, elapsed **3.727 s**. This was in-process fixture-auth HTTP on the saved private catalog, with zero source requests and one DB worker. It excludes Chrome/deployment and is not a concurrent-load result.

## Limits and rollout

Only the seven current foreign pages with structured price groups were recaptured; the other 30 current Arand products' archived section text showed no `جدول قیمت و اقامت` or room-rate table signal. Future source templates require fresh review. The source provides an airfare estimate, not live flight inventory or a payable total. Arand remains disabled outside the isolated preview. A later approved rollout must deploy the matching `offer-search-6` reader/writer, recapture affected pages, re-normalize, rebuild the target projection offline and smoke the UI; no deployment was performed here.

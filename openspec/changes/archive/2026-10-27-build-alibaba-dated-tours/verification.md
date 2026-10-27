# Verification evidence

## Source observation

Observed 2026-10-17 through an owned, immediately parked Playwright context attached to the existing operator Chrome at `http://127.0.0.1:9339`. Only the owned context was closed. Sanitized scope:

| Surface | Evidence |
|---|---|
| Tours hub | 4,487 rendered text characters and 39 tour links |
| Isfahan → Kish dated package | exact 30 Mehr–4 Aban UI, 2 travelers / 1 room, hotel choices, public chunk/result request chain; completed API result contained 65 hotel candidates |
| Russia group tour | two exact future date choices, passenger selection, ordered program/stays/transport, IRR 589,000,000 + USD 1,590 adult double-sharing components |
| Group APIs | `/gtours/all` sent only a strict future-start filter with page size 100; the crawler's former position/capacity clauses were not page behavior. Public detail responses own dates, nested rates, price items, program and tables. |

No cookie, authorization value or transient search key is retained here. Two qualification-audit route windows with zero results confirmed that a route shell is not availability.

## Bounded live crawl

Command:

```bash
.venv/bin/python -m travel_crawlers.agencies.alibaba.cli crawl \
  --db var/alibaba/archive.sqlite3 --catalog var/alibaba/catalog.sqlite3 \
  --max-requests 160 --seconds 600 --delay 0.9
```

Measured result on 2026-10-17:

| Measure | Result |
|---|---:|
| HTTP requests | 47 |
| decoded response bytes | 6,485,215 |
| retries | 0 |
| peak active requests / pool limit | 1 / 1 |
| elapsed wall time | 167.028 s |
| crawler process CPU | 74.458 s |
| crawler process `VmHWM` | 84,328 kB |
| captured source units | 1,505 (32 group products, 1,473 dated hotel rows) |
| current products | 1,493 (20 group, 1,473 package) |
| package windows | 2 complete with results, 4 confirmed empty, 0 failed |
| rejected products | 12 |

Overlapping rejection reasons were `unknown_exact_origin` 10, `unknown_ordered_stops` 2 and `unknown_accommodation_ownership` 4. Rejected observations stayed in the private archive. The measurement covers the crawler process and excludes operator Chrome. It is one bounded current group page plus six exact four-night/two-adult searches at +14 and +28 days for the reviewed Isfahan–Kish, Tehran–Istanbul and Tehran–Dubai routes, not exhaustive Alibaba inventory. The two Istanbul payloads required the documented 4 MiB decoded-response cap; the prior 2 MiB cap failed closed and published neither window.

## Fidelity checks

- The Russia fixture produces two exact departures and preserves adult double components as IRR `589000000` plus USD `1590`; it exposes no comparable IRR-only base.
- The Kish fixture keeps source `personPrice` `277647000` IRR separate from source `totalPrice` `555293000`, owns one five-star hotel and preserves `BB` meal code.
- Past group dates and zero source capacity remain retained but noncurrent. Package search-result cache expiry remains provenance; package publication instead follows the 24-hour completed-window freshness rule.
- Forced archive normalization replaces the network method with a failing sentinel and still saves successfully, proving zero network requests.
- Projection supplies the Persian registry label, a fixed date and `group_tour`; the default registry gate remains off.

## Preview and final verification

A SQLite online backup copied the shared catalog read-only into `var/alibaba/preview-catalog-grouped.sqlite3`; the shared file was not modified. Offline forced renormalization made zero network requests, grouped package rows by exact route/source-hotel/four-night stay, and retained every raw row and per-date offer. Projection `offer-search-9` rebuilt 2,245 products and 3,615 indexed search rows with Tahagasht, Dalahoo and Alibaba ready.

The 1,473 package archive rows are also 1,473 distinct `(route, departure date, source hotel)` units. They form 765 truthful `(route, source hotel, stay)` products: 708 have two date choices and 57 have one. No grouped product changes meal plan between the two observed windows. One normalized hotel-name cluster has two different source hotel identifiers; those two remain separate because the source does not prove they are the same inventory object.

CPU profiling used the same 1,505-unit retained archive and a fresh empty catalog before and after. Before grouping, 1,505 bundle saves took 13.894 process CPU seconds, 22.61 wall seconds and 1,415,104 KiB filesystem output. After grouping, 797 bundle saves took 11.649 CPU seconds, 17.37 wall seconds and 987,624 KiB output: CPU -16.2%, wall -23.2%, output -30.2%. The profile attributed the hot path to SQLite execute/transaction exits in `save_bundle` and `save_checkpoint`, not parsing or classification. A second comparison against populated private catalogs reduced forced-renormalization CPU from 256.756 to 193.398 seconds (-24.7%), wall from 269.245 to 200.928 seconds (-25.4%), and output from 3,460,512 to 2,505,408 KiB (-27.6%). The 74.458-second network crawl was not repeated because the retained evidence was sufficient for the CPU/code-path comparison and another source crawl was unnecessary.

Private v2 results at capture time:

- Alibaba meta/search: 890 current search results: 765 grouped flight+hotel products, 87 group-tour offers and 38 day-trip offers. All 1,473 dated package evidence rows remain in the archive and inside 765 detail bundles;
- `استانبول · ترکیه` appears in places and exact selection returns Alibaba packages; route-seed binding and parenthetical cleanup keep source route identity exact;
- a grouped package card showed one other date and its detail exposed both independently priced/date-owned options; the Russia detail retained four source-distinct occupancy/date choices and the summary emitted no literal separator;
- default top 20, identically in light and dark: Alibaba 9, Tahagasht 8, Dalahoo 3. Istanbul top 20: Alibaba 13, Tahagasht 7. Dalahoo has no evidenced Istanbul result;
- the owned parked CDP check made 33 v2 API requests, all HTTP 200, preserved every pre-existing operator tab, and captured 18 screenshots at 390 px across both themes, grouped package/group cards and details, Istanbul places, filters, default mixed results and Istanbul top 20;
- final UI check process: 22.75 seconds, 0.48 CPU seconds, 46,112 KiB peak RSS. Captures and `ui.json` are private under `var/health/alibaba-front/`.

Verification commands and results:

```text
.venv/bin/python -m unittest tests.test_alibaba tests.test_narvan_front tests.test_tour_refresh_deployment tests.test_unified_tours_v2 -v
  57 passed
node tests/unified_tours_ui.test.cjs
  passed
.venv/bin/python -m unittest discover -s tests -v
  544 passed, 1 skipped (optional attached Tahagasht DOM check)
openspec validate build-alibaba-dated-tours --type change --strict --no-interactive
  passed
openspec validate --specs --strict --no-interactive
  29 passed, 0 failed
```

The first baseline attempt exposed that a temporary `.venv` symlink made an existing `git check-ignore` test reject a path beyond a symlink. The untracked worktree-only symlink was removed, the focused test passed, and the complete baseline then passed. No product code changed for that environment issue.

The OpenSpec change remains active until owner/controller preview approval. Production enablement, recurring scheduling, catalog import, service restart, merge and deployment were not performed.

## Final package-detail label review

The package normalizer emits `قیمت لحظه‌ای هر نفر (جستجوی ۲ بزرگسال) — قابل تغییر` for the observed two-adult non-guaranteed rate instead of exposing `personPrice`. Package titles and route locations share the canonical place-name cleanup, so the source label `استانبول (ترکیه)` displays as `استانبول`; the exact label and raw price fields remain unchanged in `SourceObservation.raw_payload` and field-level evidence. A source-key scan of `unified-tours*.js`, `tours-gate.js` and `search_projection.py` found no Alibaba API keys (`personPrice`, `totalPrice`, `availableSearch`, `searchKey`, `selectedAccommodations`, `roomNo`, `boardCode`, `englishName`, `imageURL`) in runtime customer-facing formatters.

The final private catalog was recreated through a read-only SQLite backup of the shared catalog, then the full 1,505-unit Alibaba archive was normalized offline and projection `offer-search-9` rebuilt. The accepted pass saved all 797 grouped bundles with zero failures and zero HTTP requests; projection returned the prior 2,245 products / 3,615 indexed rows and all three agencies ready. The first fresh-copy pass encountered 31 transient SQLite locks and was rejected rather than reported as success; the clean repeat had no failures.

The owned parked CDP check refreshed all 18 light/dark 390 px captures under `var/health/alibaba-front/`. It asserted the canonical detail title, Persian rate label, absence of `personPrice`, zero API errors, and preservation of all pre-existing operator tabs. Alibaba remained at 890 results; default top 20 remained Alibaba 9 / Tahagasht 8 / Dalahoo 3, and Istanbul remained Alibaba 13 / Tahagasht 7. The final check made 34 successful API responses in 28.63 seconds using 0.45 process CPU seconds and 46,440 KiB peak RSS.

Final verification results were 58 focused Python tests passed, the unified Tours JavaScript formatter/state/adapter check passed, the complete baseline passed 545 tests with one optional attached-DOM test skipped, the active change validated strictly, and all 29 canonical specs validated strictly.

## Timetable coverage revision

On 2026-10-17 an owned immediately parked CDP context re-observed the Tehran–Istanbul page's no-date chunk/result flow, timetable requests and `/api/to-plps`, then visited all 11 public sitemap destination pages. The page defaulted to 2026-10-22 through 2026-10-26 and the final source result contained 626 hotel rows. The timetable union contained 31 positive dates from 2026-10-17 through 2026-11-16. `/api/to-plps` returned wildcard CMS configuration, not concrete inventory pairs; the 11 sitemap pages' own positive no-date searches yielded exact Tehran routes for Antalya, Istanbul, Isfahan, Kish, Moscow, Dubai, Marmaris, Singapore, Ramsar, Tbilisi and Ercan/Northern Cyprus. The independently qualified Isfahan–Kish pair makes 12 bounded candidates. Sanitized private observations are under `var/alibaba/investigation/`.

The final membership-aware bounded Istanbul run used 24 requests, 7,072,369 decoded bytes, one active connection, no retry, 114.285 seconds wall time, 16.656 process CPU seconds and 89,000 KiB peak RSS. It completed the default plus 2026-10-26 and 2026-10-27, accepted all 1,987 source rows, grouped them into 716 products, and recorded the next date as `operation_budget_exhausted`; 27 timetable dates remained deferred. The command exited 2 because incomplete coverage is deliberately a partial result. A prior wider run completed nine windows with 36 requests and 19,318,997 bytes, but its populated-catalog rewrite cost 179.817 CPU seconds; the final fresh-catalog run demonstrates the source/normalization workload separately, while production remains bounded and resumable.

Current-window reconciliation for three samples was exact:

| departure | source rows | accepted membership | distinct source hotels | published departures |
|---|---:|---:|---:|---:|
| 2026-10-22 | 626 | 626 | 626 | 626 |
| 2026-10-26 | 684 | 684 | 684 | 684 |
| 2026-10-27 | 677 | 677 | 677 | 677 |

All 8,614 retained package rows reported `isPriceGuaranteed=false`; the archive includes older windows beyond the three current memberships, while only fresh exact membership enters current normalization. Group-tour API rows expose authored IRR/USD components but no equivalent guarantee flag, so current group bundles also avoid the firm-price label.

The refreshed private multi-agency preview contains 841 current Alibaba search results. In both themes the default top 20 remained Alibaba 9 / Tahagasht 8 / Dalahoo 3, and Istanbul remained Alibaba 13 / Tahagasht 7. The owned parked CDP pass made 34 successful API responses, preserved all operator tabs, took 20.49 seconds / 0.43 process CPU seconds / 46,280 KiB peak RSS, and refreshed 18 screenshots under `var/health/alibaba-front/`.

Final verification after the membership correction: 56 focused Python tests passed, the unified Tours JavaScript suite passed, the full baseline passed 549 tests with one optional attached-DOM test skipped, the active change validated strictly, and all 29 canonical specs validated strictly.

## All-group-tours reconciliation

On 2026-10-17 an owned immediately parked 390 px Playwright context re-opened `https://www.alibaba.ir/gtours/all`. The rendered page showed `تعداد تورهای فعال : 37`. Its single public `/api/group-tours` response used only `filters[$and][0][filters[group_tour_dates][start][$gt]]=2026-10-17`, `pagination[pageSize]=100`, page 1 and the public populate/locale fields; pagination reported page 1 of 1 and total 37. No position, capacity, cookie or authorization condition was present. The five formerly omitted `position=null` cards had positive product capacities of 20–25 and future dated prices. Their full narrative programs were reviewed and added to the deterministic route review registry; all five now pass the source-quality gate.

The collector now derives the date per refresh from `self.now`, follows every advertised page, retains exact fresh listing membership, and archives listing/detail parse rejects rather than skipping them. Date classification uses an explicit date capacity when present and otherwise the source's product capacity. The observed 37-card cohort had capacities `{10: 5, 15: 1, 20: 28, 25: 3}` and no zero/unknown capacity. Across 91 captured date rows, 81 future choices were eligible and 10 past choices were retained with `past_departure`; none were sold out. The archive has a separate `choice_decisions` ledger so a rejected sibling date remains auditable even when its product has another current date. Fixture regressions exercise explicit zero capacity, mixed eligible/sold-out siblings, past dates, null position, injected-clock freshness and multi-page collection.

Publication reconciliation is exact for the observed page cohort:

| stage | products | reason |
|---|---:|---|
| page/API active membership captured | 37 | source future-date membership |
| provider listing/detail parse rejects | 0 | — |
| normalized current products | 25 | pass all mandatory source-quality fields |
| normalized noncurrent products | 12 | retained, not published |

The 12 product rejects have overlapping reasons: `unknown_exact_origin` 10, `unknown_accommodation_ownership` 4 and `unknown_ordered_stops` 2. Thus `37 - 12 = 25` published group products. These are project quality-gate rejections rather than Alibaba availability claims. The five `position=null` products are all among the 25 current products.

The fresh group-only HTTP capture used 40 requests (one listing page, 37 details, robots and sitemap), 2,026,278 decoded bytes, concurrency/pool 1, no retry, 37.081 seconds crawler wall time, 0.237 process CPU seconds and 67,068 KiB process `VmHWM` (GNU time independently measured 37.61 seconds, 0.75 CPU seconds and 65,792 KiB maximum RSS). Offline normalization made zero requests, discovered/saved all 37 bundles with zero failures, and recorded 25 current / 12 noncurrent products plus 81 eligible / 10 rejected dated choices.

The private catalog preview was updated only from this private archive. Alibaba search now contains 869 results; the five newly covered products are searchable, including `قلعه رودخان و مرداب سراوان`. The owned parked CDP pass made 38 successful v2 responses, preserved all operator tabs, and refreshed 20 light/dark screenshots under `var/health/alibaba-front/`, including `group-null-position-390-light.png` and `group-null-position-390-dark.png`. Default top 20 remains Alibaba 9 / Tahagasht 8 / Dalahoo 3; Istanbul remains Alibaba 13 / Tahagasht 7.

Final checks for this correction: 61 focused Alibaba/scheduler/v2 tests passed; the complete baseline passed 554 tests with one optional attached-DOM test skipped; strict validation passed for the active change and all 29 canonical specs. The final UI pass took 17.45 seconds, 0.44 process CPU seconds and 46,988 KiB peak RSS.

## Publication-freshness correction

The original 30-day rotation selected three dates per route per run. With four scheduled runs per day, 31 dates would take about 2.58 days to revisit (`31 / (3 * 4)`), so it could not support the project's 24-hour current-offer rule. The corrected plan publishes only a seven-calendar-day horizon (today through day 6) and shards routes rather than dates: four routes per six-hour run, three shards for all 12 routes, and an 18-hour maximum revisit interval. Each selected route refreshes every timetable row in that horizon whose `hasAnyAvailableItem` is explicitly true. A completed package window leaves current discovery automatically after 24 hours; a timetable flag without a complete positive result never enters publication.

The source's roughly 20-minute result-cache expiration remains raw price provenance only. It neither expires the offer nor starts a sub-hour refresh. Every observed non-guaranteed amount remains `indicative`, is labelled `قیمت لحظه‌ای هر نفر … — قابل تغییر`, shares the card's source-observation freshness timestamp, and links to the Alibaba page for confirmation. The package offer no longer uses the cache timestamp as `valid_until`.

Three consecutive private scheduled shards were run against one resumable archive with concurrency/pool 1, 0 retries, 0.9-second minimum pacing and the production limits of 160 requests, 900 seconds and 96 MiB decoded bytes per run. The measurements include source capture and normalization/catalog work in the crawler process and exclude operator Chrome:

| shard | routes | requests | decoded MB | wall s | CPU s | peak RSS KiB | planned full windows |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 4 | 63 | 11.134 | 254.242 | 70.031 | 92,552 | 18 |
| B | 4 | 36 | 0.061 | 46.445 | 0.439 | 67,652 | 8 |
| C | 4 | 30 | 0.505 | 34.486 | 4.120 | 68,840 | 8 |
| complete 18-hour route cycle | 12 | 129 | 11.700 | 335.173 | 74.590 | — | 34 |

The group cohort has an independent 18-hour cadence. Its measured full refresh adds 40 requests, 2.026 MB and 0.237 crawler CPU seconds. Thus a complete route-plus-group cycle is at most 169 requests, 13.727 MB and 74.827 CPU seconds across three processes/runs. Four scheduler invocations in a 24-hour day repeat one route shard. The conservative observed worst case repeats shard A and includes two group refreshes: 272 requests/day, 26.887 MB/day and 145.095 CPU seconds/day. A day with one group refresh is 232 requests, 24.861 MB and 144.858 CPU seconds. Each individual run stays below 160 requests, 96 MiB and 900 seconds; the heaviest observed run plus a coincident group refresh is about 103 requests, 13.160 MB and 70.268 CPU seconds. These are source-snapshot measurements, not an assertion that future result sizes are fixed.

The 2026-10-17 timetable/full-result reconciliation below covers the seven-day horizon at observation time. “Source dates” means explicit `hasAnyAvailableItem=true` timetable rows. “Published dates” requires a fresh, completed, nonempty full-result window, so the difference is intentional when the full result is empty, fails or contains no qualifying row.

| exact route | source-offered dates | fresh published dates | observed result |
|---|---|---|---|
| تهران → آنتالیا | 2026-10-22 | — | timetable positive; full result empty/unqualified |
| تهران → استانبول | 2026-10-18, 19, 20, 21, 22, 23 | 2026-10-18, 19, 20, 22, 23 | 2026-10-21 did not complete positively |
| تهران → اصفهان | 2026-10-18, 21, 22 | — | full results empty/unqualified |
| تهران → کیش | 2026-10-18, 19, 20, 21, 22, 23 | 2026-10-18, 19, 20, 21, 22, 23 | exact |
| تهران → مسکو | 2026-10-22 | — | timetable positive; full result empty/unqualified |
| تهران → دبی | 2026-10-22 | — | timetable positive; full result empty/unqualified |
| تهران → مارماریس | 2026-10-22 | — | timetable positive; full result empty/unqualified |
| تهران → سنگاپور | 2026-10-22 | — | timetable positive; full result empty/unqualified |
| تهران → رامسر | 2026-10-22 | — | timetable positive; full result empty/unqualified |
| تهران → تفلیس | — | — | no positive timetable date in horizon |
| تهران → نیکوزیا | 2026-10-22 | — | timetable positive; full result empty/unqualified |
| اصفهان → کیش | 2026-10-19, 22, 23 | 2026-10-19, 22, 23 | exact |
| **total** | **25 route-dates** | **14 route-dates** | only full positive membership publishes |

Group coverage remains independently reconciled against `/gtours/all`: the page/API exposed 37 active members; all 37 were captured with no listing/detail parse rejection; 25 pass the project source-quality gate and 12 remain archived/noncurrent (`unknown_exact_origin` 10, `unknown_accommodation_ownership` 4, `unknown_ordered_stops` 2, overlapping). The five formerly omitted `position=null` tours are captured and current. The query now has no position/capacity filter, derives the future boundary from `self.now` per run, paginates through `pageCount`, and classifies capacity/past dates after capture. The observed 91 date choices reconcile to 81 eligible and 10 past; no observed choice had zero capacity.

A final offline private preview rebuilt projection `offer-search-9` from a SQLite online backup of the shared catalog plus the freshness archive. Normalization saved 908 grouped Alibaba bundles with 0 failures and 0 network requests in 69.326 wall seconds / 61.632 process CPU seconds / 70,260 KiB process `VmHWM`; `PRAGMA integrity_check` returned `ok`. The projection rebuilt 2,356 products / 3,751 indexed offers with Tahagasht, Dalahoo and Alibaba ready. The generic UI exposed 1,024 current Alibaba results; default top 20 remained Alibaba 9 / Tahagasht 8 / Dalahoo 3, and Istanbul remained Alibaba 13 / Tahagasht 7 in both themes. The owned parked CDP pass made 38 successful v2 responses, preserved every pre-existing operator tab, and refreshed 20 captures under `var/health/alibaba-front/` in 23.34 seconds / 0.48 process CPU seconds / 47,164 KiB process `VmHWM`.

Final verification for this correction: 66 focused Python tests passed, the unified Tours JavaScript suite passed, the complete baseline passed 559 tests with one optional attached-DOM test skipped, the active OpenSpec change validated strictly, and all 29 canonical specs validated strictly.

## Rejected-group semantic re-audit

On 2026-10-17 an owned, immediately parked Playwright context attached to the existing operator Chrome and opened 11 of the 12 prior rejected detail pages; the twelfth record (1977) was re-audited from its fresh anonymous detail response retained in the same 37-product cohort. The context closed only its own page/context and preserved every operator tab. The rendered tables, stay text, rich-text lists and day programs agreed with the anonymous group-detail API. This exposed one extractor gap: `common.rich-text` components were not retained, so explicit departure and lodging facts in those blocks were invisible to normalization. The extractor now retains bounded plain text and list items from those owned blocks; deterministic normalization records the chosen phrase and exact source component/item or attribute path.

The before/after audit is below. “Current” means the same tour still has an independently eligible future date, positive capacity and populated booking rate; it does not promise remaining inventory.

| source id | previous rejection(s) | explicit same-tour evidence used | result after re-audit |
|---|---|---|---|
| 1974 | origin; accommodation | `content.rich-text[id=9476].items[4]`: two nights at Parsian Shiraz; the only Tehran phrase is the return leg | accommodation repaired; remains rejected for `unknown_exact_origin` |
| 1975 | origin; accommodation | `content.rich-text[id=9482]`: `زمان و مکان حرکت ... از میدان آرژانتین`; `attributes.stayDescription`: one hotel night (vehicle night excluded) | current |
| 1977 | accommodation | `attributes.stayDescription`: two nights at Hotel Zariwar; written Persian night count | current |
| 1980 | origin | `content.simple-block[id=11241].description`: departure from Argentina Square | current |
| 2063 | origin | `attributes.transportDescription`: round-trip flight, together with `content.simple-block[id=11631].description`: return to Tehran | current; neither phrase would qualify alone |
| 2068 | origin; ordered stops | `content.table.item[id=3410]`: departure from Imam Khomeini Airport, Tehran; item 3412: `تهران - گوانجو - تهران` | current; Guangzhou is the ordered middle stop |
| 2075 | origin; ordered stops | `content.table.item[id=3499]`: departure from Imam Khomeini Airport, Tehran; item 3501: `تهران - گوانجو - تهران` | current; Guangzhou is the ordered middle stop |
| 2082 | accommodation | `attributes.stayDescription`: one night in an equipped desert lodging; bus night excluded | current |
| 2083 | origin | `content.table.item[id=3582]`: Mahan departure from Imam Khomeini Airport, Tehran | current |
| 2103 | origin | `content.table.item[id=3750]`: `ساعت ۲۳:۵۵ از تهران` | current |
| 2119 | origin | `content.table.item[id=3932]`: `ساعت ۲۳:۵۵ از تهران`; transport also publishes the closed Tehran–Isfahan–Tehran route | current |
| 2123 | origin | `content.table.item[id=3974]`: Imam Khomeini Airport, deterministically mapped to Tehran | current |

The fresh bounded group recapture made 40 HTTP requests, decoded 2,026,278 bytes, used one pooled connection with no retry, and took 37.248 crawler wall seconds / 0.271 crawler process CPU seconds / 66,644 KiB process `VmHWM`. Final offline normalization made zero requests and took 2.510 wall seconds / 1.296 process CPU seconds / 66,912 KiB `VmHWM`. It reconciled all 37 source members to 36 current products and one retained noncurrent product (1974, exact origin still unknown); 81 future choices were eligible and 10 past choices remained archived. Compared with the previous 25 current / 12 rejected result, 11 false quality rejects were repaired without weakening the counterexample: a return-to-Tehran phrase alone still yields no origin.

The 24-hour package plan remains the measured plan in “Publication-freshness correction”: a seven-calendar-day publication horizon, four exact routes per six-hour shard and a complete 12-route cycle every 18 hours. The three measured shards total 129 requests, 11.700 MB and 74.590 process CPU seconds per 18-hour route cycle; an independent group refresh adds 40 requests, 2.026 MB and 0.237 CPU seconds. The conservative measured day, including repeated heavy shard A and two group refreshes, is 272 requests, 26.887 MB and 145.095 CPU seconds across bounded processes. Any package window or group membership not positively refreshed within 24 hours leaves current publication.

The final private preview used a SQLite online backup of the shared catalog, offline-normalized the measured seven-day package archive, then overlaid the fresh 37-product group cohort and rebuilt projection `offer-search-9`; the shared catalog was untouched and `PRAGMA integrity_check` returned `ok`. It exposed 1,087 current Alibaba results. An owned parked 390 px CDP check made 42 successful v2 API responses, preserved every operator tab and refreshed 22 light/dark captures under `var/health/alibaba-front/`, including `group-recovered-origin-390-{light,dark}.png`. The recovered Ramsar card displayed Tehran as its origin. Default top 20 remained Alibaba 9 / Tahagasht 8 / Dalahoo 3 and Istanbul remained Alibaba 13 / Tahagasht 7 in both themes. The check took 23.91 wall seconds / 0.58 Python CPU seconds / 47,756 KiB Python `VmHWM`.

Final verification for the semantic correction: 71 focused Alibaba/scheduler/v2 Python tests passed; the unified Tours JavaScript suite passed; the complete baseline passed 564 tests with one optional attached-DOM test skipped; the active OpenSpec change and all 29 canonical specs validated strictly.

## Thirty-day four-shard coverage correction (2026-10-17)

This section supersedes the earlier seven-day/three-route-shard plan. An owned 390 x 500 Playwright context attached to the existing operator Chrome at `127.0.0.1:9339`, was parked immediately with the project helper, and visited the nine disputed route pages sequentially. Only that owned context was closed; all operator tabs were preserved. The check compared the page's no-date selection, its timetable call, and an exact two-adult (`rooms=2`) four-night chunk/poll. A second anonymous bounded audit repeated the nine exact chunk/polls in 18 requests / 202,947 decoded bytes / 16.283 wall seconds / 0.040 CPU seconds, with pool/concurrency one and no retry.

Two source-contract defects explained the false route availability. Appending `/0` to a timetable URL produced rows marked available with zero nights and zero price on routes whose page actually called the no-price URL and had no positive exact window. Those rows are now rejected. Separately, Tehran–Isfahan returned a finished response containing 75 `plpItems`, `totalResultCount=75`, `filteredResultCount=75` and `errorCode=0` while `hasResult=false`; row/count reconciliation now wins, with the contradictory flag retained as provenance. Exact completed zero-row results still remain empty.

| route | latest qualified timetable dates | fresh positive published dates | exact/CDP result and disposition |
|---|---:|---:|---|
| Tehran–Antalya | 0 | 0 | 2026-10-22..26, 4 nights, rooms 2: chunk true; finished poll false/0/error 0. Page showed only nearby 5–7-night alternatives, not this exact stay. |
| Tehran–Istanbul | 28 | 27 | all four date shards attempted; 2026-10-17..21 finished false/0/error 0 and is not published |
| Tehran–Isfahan | 3 | 3 | 2026-10-18..22: finished, 75 reconciled rows despite `hasResult=false`; published |
| Tehran–Kish | 27 | 26 | all four date shards attempted; 2026-10-17..21 finished false/0/error 0 and is not published |
| Tehran–Moscow | 0 | 0 | exact 2026-10-22..26 finished false/0/error 0 |
| Tehran–Dubai | 0 | 0 | exact 2026-10-22..26 finished false/0/error 0 |
| Tehran–Marmaris | 0 | 0 | exact 2026-10-22..26 finished false/0/error 0; rendered page also reported unavailable |
| Tehran–Singapore | 0 | 0 | exact 2026-10-22..26 finished false/0/error 0 |
| Tehran–Ramsar | 0 | 0 | exact 2026-10-22..26 finished false/0/error 0; rendered page also reported unavailable |
| Tehran–Tbilisi | 0 | 0 | exact 2026-11-01..05 finished false/0/error 0 |
| Tehran–Nicosia | 0 | 0 | exact 2026-10-22..26 finished false/0/error 0 |
| Isfahan–Kish | 7 | 7 | all qualified timetable dates produced reconciled rows |

Thus the latest source timetable exposed 65 positive exact four-night date rows across the reviewed route pairs; 63 produced current rows and two produced definitive empty exact results. No source-positive date is unexplained or failed. Three earlier Istanbul `package_result_poll_incomplete` checkpoints (2026-10-27, 10-31 and 11-04) recovered on the next matching shard with the widened bounded poll, and the newly observed 10-19 date was captured on that same under-24-hour revisit. Invalid timetable rows remain archived with `timetable_stay_invalid`, `timetable_price_missing` and/or `timetable_inventory_not_positive` rather than entering publication.

The steady schedule assigns a check-in date by ordinal modulo four and runs one shard every six hours across all 12 routes. Timetable refreshes are staggered three routes per run; successful checkpoints for the other nine are reusable only below 24 hours. The measured package-source workload was:

| date shard | requests | decoded MB | positive/empty windows |
|---:|---:|---:|---:|
| 0 (corrected revisit) | 72 | 18.036 | 14 / 0 |
| 1 | 96 | 15.420 | 14 / 0 |
| 2 | 124 | 18.481 | 17 / 2 |
| 3 | 81 | 18.878 | 18 / 0 |
| **package day** | **373** | **70.814** | **63 / 2** |

The original growing-catalog run exposed an SQLite hot path: shard 2 spent 712.367 process CPU seconds and 21:31 wall time because product replacement cascades scanned unindexed child ownership columns. A controlled 20-product populated-catalog profile attributed 11.481 of 13.590 seconds to `TourCatalog.save_bundle`/SQLite execute. Bounded catalog transaction batches plus ownership indexes reduced the same profile to 0.770 seconds in `save_bundle` and 2.674 seconds total. A full 1,027-product populated-catalog forced rewrite then measured 136.625 process CPU seconds, 198.269 wall seconds and 78,576 KiB process `VmHWM`; a fresh final catalog build measured 113.495 CPU seconds, 223.623 wall seconds and 80,112 KiB. Both normalization runs made zero network requests.

Using the measured populated-catalog rewrite plus the largest measured source-only CPU (6.350 seconds), the conservative steady ceiling is 142.975 CPU seconds per package run, 571.900 seconds (9.53 CPU-minutes) per four-run package day, and at most 86,508 KiB process peak RSS. Source-only shard 0 measured 289.287 wall seconds / 5.068 CPU seconds / 85,872 KiB; shard 3 measured 302.660 wall seconds / 6.350 CPU seconds / 86,508 KiB. Sequential source plus populated normalization is therefore about 501 seconds at the measured maximum, within the 900-second cap. The independent group cohort costs 40 requests, 2.026 MB, 0.271 CPU seconds and 66,644 KiB per due refresh. Even the conservative two group refreshes per day produce 453 requests, 74.867 MB and about 572.442 CPU seconds (9.54 minutes) total. The per-run request cap is 200 so the largest measured package shard (124) plus a due 40-request group refresh fits without truncating either freshness cohort.

The private staged catalog passed integrity and foreign-key checks and projected 1,243 current Alibaba results: 1,027 grouped flight+hotel packages plus 216 group-tour offer results from 37 group products. The earlier 37-product group reconciliation remains unchanged: 36 products pass the quality gate, source id 1974 remains archived for unknown exact origin, 81 future choices are eligible and 10 past choices remain rejected. The full 12-record origin/accommodation/stop before/after table immediately above remains the evidence for the 11 repaired false rejections.

The parked 390 px preview check passed 42 v2 API responses with no errors, preserved every operator tab, and refreshed 22 light/dark screenshots under `var/health/alibaba-front/`. Default top 20 remained Alibaba 9 / Tahagasht 8 / Dalahoo 3; Istanbul top 20 remained Alibaba 13 / Tahagasht 7. The check took 23.82 wall seconds / 0.50 Python CPU seconds / 47,828 KiB Python `VmHWM` (browser excluded).

Final verification for this revision: 73 focused tests passed; the full isolated baseline passed 569 tests with one optional attached-DOM test skipped; the active change and all 29 canonical specs validated strictly. The CDP preview check passed as recorded above.

## Route-specific stay-length coverage correction (2026-10-17)

An owned 390 x 500 Playwright context attached to the existing operator Chrome on loopback CDP and was parked immediately with the project helper. It visited the 11 source-friendly destination pages sequentially, recorded only sanitized request paths/scopes and closed only its own context. Every pre-existing operator tab was preserved. The page flow exposed route-specific initial stays and the anonymous `calender-events`, `calendar` and timetable APIs. A bounded direct probe then used one pooled connection and 0.9-second pacing to read the default, promoted choices and no-price timetable rows. The metadata warm-up made 117 requests / 0.201 MB in 104.830 wall seconds / 0.229 process CPU seconds.

The current source candidate set is the union of exact promoted calendar-event pairs and positive no-price timetable rows for the route's source-listed stay lengths. Publication still requires a completed nonempty full result. After four shards plus bounded checkpoint resumes/catch-up, every current candidate has a completed positive or completed empty checkpoint:

| exact route | source date + nights pairs | source nights | fresh positive | completed empty | unexplained |
|---|---:|---|---:|---:|---:|
| Tehran–Antalya | 8 | 4, 5, 6, 7, 8 | 7 | 1 | 0 |
| Tehran–Istanbul | 54 | 4, 5 | 53 | 1 | 0 |
| Tehran–Isfahan | 11 | 3, 4 | 8 | 3 | 0 |
| Tehran–Kish | 57 | 3, 4 | 57 | 0 | 0 |
| Tehran–Moscow | 6 | 4, 6, 7 | 0 | 6 | 0 |
| Tehran–Dubai | 6 | 4, 5 | 0 | 6 | 0 |
| Tehran–Marmaris | 6 | 4, 7, 8 | 0 | 6 | 0 |
| Tehran–Singapore | 6 | 4, 6, 8 | 0 | 6 | 0 |
| Tehran–Ramsar | 6 | 3, 4 | 0 | 6 | 0 |
| Tehran–Tbilisi | 5 | 3, 4 | 0 | 5 | 0 |
| Tehran–Nicosia | 6 | 4, 5, 6 | 0 | 6 | 0 |
| Isfahan–Kish | 16 | 3, 4 | 15 | 1 | 0 |
| **total** | **187** | **3–8** | **140** | **47** | **0** |

Thus the fixed four-night assumption was a real false negative for Antalya and for additional Istanbul/Kish/Isfahan products. It was not the only reason for the remaining outbound zeros: the other routes advertised exact alternate stays, but every attempted scope finished with zero result rows at observation time. Those empty responses remain attributed to their exact date + night pair and do not classify the entire route permanently empty.

Offline normalization retained 45,055 accepted source hotel rows and emitted 2,087 route + source-hotel + nights products: 258 three-night, 1,027 four-night, 784 five-night and six each for six, seven and eight nights. The per-route products were Isfahan–Kish 79 each at three/four nights; Tehran–Antalya six each at five/six/seven/eight nights; Tehran–Istanbul 779 four-night and 778 five-night; Tehran–Isfahan 100 three-night and 90 four-night; Tehran–Kish 79 each at three/four nights. Different stays did not merge. A forced fresh-catalog rebuild made zero network requests and took 793.441 wall seconds / 342.403 process CPU seconds / 86,984 KiB `VmHWM`; the normal unchanged incremental pass discovered 2,087, saved 0, skipped 2,087 and took 7.720 wall / 7.690 CPU seconds / 83,440 KiB.

The first live pass proved the former 200-request and 900-second limits too tight. The provider now uses 300 requests and 1200 seconds while retaining 96 MiB, one connection and 0.9-second pacing. The table conservatively combines the measured interrupted pass and immediate checkpoint resume where needed; this double-counts the resumed route-metadata requests, so it is an upper measurement for a single 1200-second run:

| shard | exact scopes completed | requests | decoded MB | wall seconds | process CPU seconds | peak RSS KiB |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 46 | 274 | 33.718 | 866.373 | 11.204 | 86,964 |
| 1 | 51 | 241 | 39.207 | 906.224 | 13.857 | 86,760 |
| 2 | 44 | 276 | 38.292 | 974.025 | 12.528 | 85,984 |
| 3 | 50 | 283 | 34.498 | 972.267 | 10.974 | 85,596 |
| **package day** | **191 attempts across rolling snapshots** | **1,074** | **145.715** | **3,718.889** | **48.563** | **86,964 max** |

Four normal incremental normalizations add about 30.760 CPU seconds/day. The independent group refresh adds 40 requests / 2.026 MB / 0.271 CPU seconds when due; a conservative two group refreshes/day yields 1,154 requests / 149.767 MB / about 79.865 process CPU seconds (1.33 CPU-minutes) including incremental normalization. A first forced catalog rebuild is a deployment warm-up cost, not a six-hour steady-state cost. A source pair that appears after its own shard is attempted on the next matching shard no more than 18 hours later; until then it is not published. Any positive result older than 24 hours automatically leaves current discovery.

The private preview replaced only Alibaba package products in the prior mixed-agency snapshot, re-normalized all 37 group products from retained evidence, rebuilt projection `offer-search-9`, passed integrity/foreign-key checks and exposed 2,303 current Alibaba offer results. The owned parked UI check passed 41 v2 responses with no API errors, preserved every operator tab and refreshed 22 light/dark screenshots under `var/health/alibaba-front/`. Default top 20 remained Alibaba 9 / Tahagasht 8 / Dalahoo 3; Istanbul was Alibaba 14 / Tahagasht 6. The check took 26.17 wall seconds / 0.46 Python CPU seconds / 47,764 KiB Python `VmHWM` (browser excluded). The group cohort remains 36 current of 37 source members; source id 1974 remains noncurrent for unknown exact origin.

Final verification for the stay-length correction: 112 focused Alibaba, scheduler, catalog and unified-search Python tests passed; the unified Tours JavaScript formatter/state/adapter check passed; the complete isolated baseline passed 572 tests with one optional attached-DOM check skipped; the active change validated strictly; and all 29 canonical specs validated strictly. A cursor regression found during the focused run was corrected so a true global interruption during route metadata traversal cannot advance the persisted shard, while an individually failed scope cannot starve the remaining daily shards.

## Generic related date, hotel and rate choices (2026-10-18)

The catalog continues to retain bounded route + source-hotel + stay products and every source-owned offer. Alibaba package products now declare an opaque route + nights `card_family_id` and the supported `date`, `hotel` and `price` axes. Projection `offer-search-10` indexes all 47,935 owned offer rows, evaluates every active filter against one row, and only then presents one card per explicit family. Providers without reviewed family metadata fall back to the offer identity; this preserved Arand's distinct price/hotel groups and the existing Tahagasht, Dalahoo and Narvan behavior.

The private Isfahan–Kish three-night family contains 9 current dates, 79 hotel products and 587 owned date/hotel/rate choices. Its compact card reports those counts without listing the matrix. Detail first returns the sorted date axis; selecting one exact date returns only the 77 compatible hotel/rate choices observed for that date. Selecting another date refetches its compatible choices and selecting a hotel/rate loads that product's full owned room and price detail. Four-night stays remain a separate family. No price conversion or cross-offer borrowing occurs.

The private projection rebuild covered 3,572 products and 47,935 offer rows in 73.05 wall seconds / 72.00 process CPU seconds / 165,876 KiB peak RSS with Alibaba enabled. The earlier forced offline normalization saved 2,087 Alibaba products from retained evidence with zero network requests in 411.172 wall seconds / 406.068 process CPU seconds / 89,220 KiB peak RSS. The larger CPU cost is the explicit price/date relationship matrix and remains an optimization target before publication.

The owned parked 390 px CDP pass made 44 successful v2 responses with zero errors, preserved every operator tab and refreshed 24 light/dark captures under `var/health/alibaba-front/`, including `package-family-card`, `package-family-detail` and `package-family-date-changed`. It took 80.67 wall seconds / 0.58 Python process CPU seconds / 48,092 KiB Python peak RSS (browser excluded). The default top 20 was Tahagasht 11 / Alibaba 5 / Dalahoo 4 in both themes; Istanbul was Tahagasht 18 / Alibaba 2. Alibaba exposed 228 cards: 12 package families plus offer-level group-tour choices. Cold private API observations were about 3.12 seconds for meta, 1.73 seconds for default search, 5.10 seconds for strict Alibaba Isfahan–Kish search and 0.58 seconds for family detail. Search therefore still exceeds the preferred 500 ms interactive target on this 47,935-row private matrix; the active change is not archived and publication remains pending.

Final verification passed 112 focused Python tests, the unified Tours JavaScript formatter/state/adapter check, and the complete 573-test isolated baseline with one optional attached-DOM test skipped. The active change and all 29 canonical specs validated strictly, and `git diff --check` passed.
## Production rollback analysis (2026-10-26)

The first production rehearsal was stopped before Alibaba publication because
the existing catalog failed during `TourCatalog` schema initialization with
`sqlite3.OperationalError: no such column: family_id`. This exposed an index
ordering defect: the combined schema attempted to create family indexes before
the projection migration added family columns. The follow-up migration and
copy-only rehearsal are tracked in task group 14; no production catalog or
service is modified by that work.

## Safe-upgrade and copy rehearsal evidence (2026-10-26)

- `tests/test_catalog_schema_upgrade.py` constructs a pre-family (7d5b999-shaped) catalog with `offer_search` lacking the family/option columns, opens it with the new `TourCatalog`, verifies the columns and dependent indexes, searches successfully before rebuild, rebuilds, and searches successfully afterward. The migration is idempotent and dependent indexes are created only after column/table upgrades.
- `UnifiedTours` now serves a structurally readable legacy projection regardless of its older version marker. `ProjectionRebuildNeeded` remains only for a missing projection table; the focused stale-version API tests cover the fallback.
- Rehearsal source: SQLite backup API copy of `var/travel-catalog/catalog.sqlite3` at `var/health/alibaba-publish/rehearsal/catalog.sqlite3`; no production file or service was opened writable. The second run used copy-on-write seeds of existing agency archives so the full import path retained legacy Tahagasht tables. Command used a private `TRAVEL_CATALOG_PATH`, `TRAVEL_CRAWL_DATA_DIR`, `--catalog`, `--state-dir`, and process-only `ALIBABA_TOURS_ENABLED=1` (plus the other agency gates).
- Before copy counts (`offer_search`): arand 165, dalahoo 1038, narvan 26, tahagasht 1460; Alibaba absent. After the completed projection: Alibaba 9204, arand 168, dalahoo 1038, narvan 26, tahagasht 1460 (products: Alibaba 1875, arand 166, dalahoo 998, narvan 26, tahagasht 479). `UnifiedTours` on the copy returned 33 Alibaba family results (5 returned at limit 5), proving search works after rebuild.
- Refresh result was intentionally partial because the bounded Alibaba shard recorded `incomplete_package_windows=true` (116 requests, 30,511,670 bytes, 685.392 s wall, 171.72 s process CPU, 90,728 KiB crawler VmHWM) and therefore returned its source-failure status despite saving 1,875 products; all five agency projection states were `ready`. The full seeded rehearsal completed in 31:28.09 wall, 275.08 s user + 137.50 s system CPU, and 133,276 KiB peak RSS. This is well within the six-hour timer window, but Alibaba's partial shard must remain visible to the controller rather than being represented as an exhaustive refresh.
- Other bounded crawler metrics: Tahagasht 1,351 requests / 228,729,786 bytes / 1,108.669 s; Arand 5 / 561,239 / 12.487 s; Dalahoo 3 / 957,971 / 12.785 s; Narvan 24 / 11,499,703 / 19.357 s. The first empty-archive rehearsal also exposed `tour_details` absence during import; it was not treated as a migration success and was rerun with known-good archive seeds.
- Validation: focused migration/refresh/v2 suite 87 tests passed; `openspec validate --specs --strict` passed all 29 canonical specs. Baseline suite is run after this evidence update before commit.

## Production post-deploy diagnosis (2026-10-27)

- The live Alibaba run saved 313/313 attempted items with zero item failures. Its coverage was `planned=12`, `qualified=3`, `failed=9` (the nine were timetable-cached/deferred route scopes, not failed HTTP requests), `package_windows complete=7`, `empty=2`, `deferred=21`, and `incomplete_package_windows=true`. The non-zero CLI status was therefore too strict for a healthy rotating shard. Tasks 15.1 and 15.2 change the CLI to fail only when an attempted item fails, while preserving the coverage event and 24-hour publication gate. Steady state requires each route/date/night scope to be selected by its persisted shard once per day; with four six-hour shards, a positively available scope is revisited within 24 hours, while this run's 21 deferred scopes remain unpublished until their shard.
- The rehearsal's 9,204 Alibaba offer rows versus production's 582 reflects different snapshots: the rehearsal started from a seeded large archive and rebuilt all retained eligible rows, whereas production published only the fresh current shard (313 saved items, 582 indexed rows after family/current filtering). It is not evidence that production lost the 9,204 rows; the next daily shards replace/expire rows according to the 24-hour current-offer gate.
- Dalahoo's warning was stale checkpoint state. Production had five failed Dalahoo checkpoints from the 06:21 partial run, but the 09:43 run was complete (`failed=0`, 134 saved). `_warnings` now consults the latest `crawl_runs` summary and clears the warning after that complete run; historical checkpoints remain for resumability. If no crawl-run record exists, the previous checkpoint fallback remains.
- The 920.1 MB systemd peak is the whole refresh service across sequential agency crawls, SQLite writes and projection rebuild, not a single crawler RSS. The fresh-process rehearsal measured 133,276 KiB peak RSS; Alibaba itself was 90,728 KiB VmHWM and 171.72 CPU seconds. The phases most likely dominating systemd memory are the 229 MB Tahagasht response/archive workload plus SQLite/catalog/projection page cache; per-process crawler metrics exclude that shared page cache and parent/service accounting.
- Focused status/warning tests: 75 passed; baseline: 581 passed, 1 skipped; strict OpenSpec: 29/29 passed. Task 15.3 remains open because the mandatory signed launch check could not reach the live app.

## Live signed launch check (2026-10-27)

The owned CDP check preserved all operator tabs but failed before navigation at stage `signed-navigation` (`error_type=Error`). The configured URL `https://jeans-sleeping-shareholders-tamil.trycloudflare.com` failed DNS resolution; the controller-provided Tailscale URL `https://sapo-nuc14rvk-b.tailc5f111.ts.net` failed with `ERR_CONNECTION_REFUSED`. No page loaded, so no authenticated assertions or screenshots could be truthfully captured. Evidence is at `var/health/alibaba-publish/launch-check/verification.json`; archive and production follow-up remain blocked pending a reachable live URL/tunnel.

## Live signed launch check (2026-10-27, refreshed tunnel)

Using the controller-provided public URL from `var/telegram/public-url.json`,
an authenticated signed launch was opened in one `small_page` background tab
attached to the existing operator Chrome. `initData` was non-empty, `#guest`
was hidden, unified Tours rendered 20 cards, and an Alibaba card/detail loaded
in both light and dark 390 px captures. Visible Tours text had no U+00B7 middle
dot adjacent to Persian/Arabic digits and no `— —`; the Antalya title was
`تور تهران به آنتالیا — ۴ شب`. Document width matched the viewport and no
non-app agency hosts were contacted. Operator tabs remained intact. Captures:
`var/health/alibaba-publish/launch-check-3a06b0e/`.

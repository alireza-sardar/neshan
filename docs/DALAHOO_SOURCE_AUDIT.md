# Dalahoo source structure and crawler blueprint

Audit date: **2026-10-12, approximately 07:08–07:28 UTC**. Source: <https://dalahoo.com/>. Requested scope: structural audit for developing a new agency crawler. Dalahoo was not registered during this audit; no provider, catalog import, booking or deployment was added.

## Findings and implementation decision

Build the recurring collector around **anonymous HTTP HTML**, using pooled `aiohttp` connections. The attached operator Chrome demonstrated that current Persian listings and sampled details are server rendered. Date/group/photo listing views only reveal preloaded content; the sampled registration/count controls calculate totals locally. There was no observed upstream flight/hotel inventory quote request in those interactions.

The difficult work is faithful extraction: trip IDs can identify visa services or expired departures; recommendations and responsive copies repeat links; foreign prices belong to complete multi-hotel itineraries; departure years and capacity must come from current offer blocks rather than SEO titles. A published offer still requires agency confirmation.

This audit maps every tour-related URL/template family discovered in the navigation and six sitemap children, with representative DOM/HTTP observations. It does **not** download all 800 trip pages, prove every historical template, or verify seats/hotel inventory. Account, agent, job, review, discount-code submission, payment and personal-information flows are outside the collection scope.

### Source qualification record

Applying the [agency quality gate](AGENCY_SOURCE_QUALITY.md), the verdict is **proceed with a restricted Persian fixed-departure prototype**, followed by normalized qualification before registration. The public source supplies the necessary ingredients in the sampled active templates. Restrict English custom itineraries, visa/services, expired tours and undated destination articles from current Tours admission. Do not claim all 146 listing candidates pass the gate: only six active Persian details were examined.

| Sample template / count | Route/origin | Timing | Transport | Accommodation | Applicable price | Current signal / disposition |
| --- | --- | --- | --- | --- | --- | --- |
| Nature one-day `33417` / 1 | Evidenced meeting point and program | Evidenced year-qualified departure | Evidenced main bus/local vehicle; exact local mode unspecified | Not applicable | Evidenced ticket/count basis, meal variant | Fresh card + limited future departure + public online preview; candidate |
| Domestic overnight `33612` / 1 | Evidenced meeting point/day program/stays | Evidenced date; fractional duration needs faithful model mapping | Evidenced VIP bus, overnight vehicle | Evidenced named hotel/city/nights/category; group-room rules/supplement | Evidenced base price and separately labelled supplement | Fresh available future listing + relevant registration choices; candidate |
| International `33372`, trek `33375` / 2 | Evidenced origin and ordered programs; connection wording conflicts on South Africa | Evidenced dates; exact ticket times unsupported | Evidenced air/local transport legs; local vehicle subtype/flight numbers unsupported | Evidenced complete hotel/city/night combinations; substitution clause | Evidenced per-traveler room rates; indicative airfare, visa/final payable total not settled | Fresh available future cards + temporary-registration controls; candidates requiring price qualifications |
| Onsite evening `33617` / 1 | Evidenced Tehran venue/program; title region is not the venue | Evidenced date/evening timing; half-day label | Intercity transport not applicable to this onsite experience | Not applicable | Evidenced ticket/count basis; restaurant credit separate | Fresh limited future card + public online preview; candidate |
| City walk `33670` / 1 | Evidenced exact entrance/meeting address/program | Evidenced date/start, approximate return | Evidenced walking activity; no vehicle asserted | Not applicable | Evidenced published ticket price; no room rate | Fresh available future listing + registration choices; candidate |
| Expired `31359` / 1 | Useful historical route/stays | Past, explicitly closed | Historical bus facts | Historical stay evidence | No current applicable rate | Historical, rejected from current scope |
| Visa `19260` / 1 | Tour route unsupported/not applicable | Tour departure unsupported | Not applicable | Not applicable | Service price only | Rejected as non-tour |
| English itinerary `89` / 1 | Evidenced numbered route | Future fixed or working flexible travel date unsupported | Partial/unknown for complete offer | Partial/unknown for complete offer | Index labels conflict; no qualified date-specific rate | Unknown/noncurrent; retain research separately |
| Destination landing examples / 2 | Editorial routes/alternatives, not offer-owned departure routes | Current departure unsupported in these sampled panels | Editorial, not a qualified offered leg | Editorial, not an offered stay combination | Qualified departure rate unsupported | No qualifying current offer; contact form is insufficient |

Counts: **8 Persian detail records examined: 6 current-source candidates and 2 excluded; 1 English detail and 2 destination panels remain outside current scope.** Candidate means source ingredients were observed, not acceptance of a persisted bundle or confirmed inventory. The implementation must test complete narrative extraction, each offer's enabled action and negative overrides before setting `currently_offered`. Unknown hotel stars, flight identity/times, vehicle subtype, age boundaries and final mixed-currency payable totals stay explicit rather than being filled from assumptions.

## 1. Discovery map

`robots.txt` returned `User-agent: *` and `Allow: /`. `sitemap.xml` points to six public XML files:

| Sitemap | URL records | Structural role |
| --- | ---: | --- |
| `sitemap_tour.xml` | 800 | `/trip.cfm?id=…`; mixed tours, departures and visa/services, including expired pages |
| `sitemap_destination.xml` | 254 | `/destination.cfm?loc=1|2&id=…`; destination articles and associated departures/contact panels |
| `sitemap_blog.xml` | 2,581 | `/news.cfm?id=…`; blog/editorial content, not offer discovery |
| `sitemap_static_daily.xml` | 5 | Home, blog index (`services.cfm`), primary tour categories |
| `sitemap_static_weekly.xml` | 27 | Destination index, seasonal campaigns, tour-style categories |
| `sitemap_static_yearly.xml` | 3 | Contact/about/feedback; ancillary metadata |

There were **3,670 URL records, 3,669 unique URLs** across these children. Those numbers describe indexing, not bookable inventory. Sitemap discovery can supplement current membership and historical research; membership in the sitemap alone cannot make an offer current.

### Listings, styles and campaigns

| Template | Observed behavior / safe discovery boundary |
| --- | --- |
| `/tourlist.cfm?type=1` | Foreign tours; 3 unique `.trippack` IDs in the observed page |
| `?type=2` | Domestic tours; 67 unique `.trippack` IDs |
| `?type=3` | One-day/short experiences; 76 unique `.trippack` IDs, including half-day city experiences |
| `?type=5` | Visa and special services; 119 unique `.trippack` IDs; exclude from the tour-offer scope |
| `?tab=…` | Style facets; all 18 navigation styles were fetched anonymously |
| `?type=10&id=2` | Current مهر campaign |
| `?type=10&id=3`, `/norouz.cfm` | Redirect/direct New Year campaign; explicit no-tour result at audit time |
| `?type=10&id=4|5|6` | Redirect to `/404.html`, which returns HTTP 200; soft errors |
| `?type=1&yseason=14053` | Published autumn chip, same 3 IDs as the unfiltered foreign list in this snapshot |
| `?type=2&chandrooze=1` | Published multi-day chip, same 67 cards in this snapshot; do not assume additional filtering beyond the observed response |

The primary Persian category union was **146 distinct trip IDs** (3 + 67 + 76, with no overlap between the observed domestic and one-day card sets). These are **listing candidates**, not 146 normalized/confirmed bookable bundles. The homepage's one-day navigation count was 37 while the full listing had 76 card IDs: do not use navigation counts as completeness checks or truncate the listing to them.

Style tabs: nature `2`, culture/city `4`, desert `33`, urban experiences `20`, trekking `16`, climbing `17`, cycling `18`, wildlife `23`, camping `32`, forest `34`, safari `22`, rafting `28`, astronomy `25`, children `7`, festivals/events `30`, Tehran `31`, non-Persian language `29`, adventure `6`.

Cycling, rafting, astronomy, children, festivals/events, non-Persian language and adventure returned the explicit text **`در حال حاضر توری برای اجرا وجود ندارد.`** in the sampled default requests. These pages still include navigation trip links, including a visa link. Page-wide `trip.cfm` anchors are therefore an unsafe current-offer detector. Style classification can overlap; deduplicate only by the evidenced trip ID, preserving category membership.

### Other URL families

- `/destinationlist.cfm`: destination discovery; `/destination.cfm?loc=1&id=29962` (Liپار/Chabahar) and `loc=2&id=16834` (Tunisia) are landing articles, not automatically dated offers. Destination pages can expose lead/contact forms without current departures. Keep their editorial route/options apart from offer facts.
- `/trip.cfm?id=…`: primary Persian dated-tour detail **and** service detail. Representative IDs: `33417` one day, `33612` multi-day domestic, `33372` international multi-hotel, `33375` trek, `33617` cultural evening, `33670` half-day city walk, `19260` China visa, `31359` expired domestic.
- `/compare.cfm?id=33372,33375,`: observed comparison URL constructed by source JavaScript. It loads separate tour columns/tables; supplementary cross-check only, not a canonical new product or rate association.
- `/en/index.cfm`, `/en/services.cfm?id=4`, `/en/news.cfm?id=89`: separate English inbound/custom itinerary family. Detail `89` has a 16-day itinerary; no fixed future departure or inventory was evidenced. `/en/services.cfm?type=1&id=4&page=2` is an actual published pagination link and changes the linked article set. The visible index exposes pages 1–10; only pages 1–2 were sampled. English homepage secondary teasers have apparent price/duration label swaps (for example `7$ | 497 Days` alongside a seven-day title). Do not normalize those teasers as reliable rates/durations.
- Persian `/services.cfm` is a paginated **blog**, despite its filename. Blog, English articles, PDF catalogues, image galleries, maps, customer/agent portals and company pages are supporting families, not primary current-offer membership. PDF links may use backslashes and older dated filenames; retain provenance, do not override current HTML with them.

## 2. DOM ownership and cardinality

| Source group | Owned facts and normalization boundary |
| --- | --- |
| `#moreInfo .trippack` | One dated departure/variant ID, title/subtitle, explicit date/duration, headline money and detail URL; multiple anchors inside one card are the same reference |
| `#tlist_rows`, `#tlist_rows2` | Preloaded attraction-group/date views; capacity labels and date ranges. Associate rows with their own linked trip IDs; responsive fragments repeat facts |
| `.tabledate`, `#calendar` | Calendar presentation, holidays and tour links. Not prices, room types or a list of independent offers |
| `article.tour .tripline .name h1` | Primary detail identity; scope adjacent headline date, capacity and money to the same `.tripline`, excluding promotions/recommendations |
| Labelled “این سفر در یک نگاه” block | Exact meeting point, dated movement time, transport, region/country, duration, included-meal/overnight summaries |
| Numbered “برنامه سفر” entries | Ordered day/date/activities/overnight evidence; preserve chronology and field evidence before flattening |
| `section.tableres2 .show_details table` | Daily meals/overnights; breakfast/lunch/dinner group headers and `rowspan`/`colspan` own columns. Some extra cells repeat text for mobile display, not extra meals or rooms |
| `#tb_hotel` | **One complete package**: labelled room/traveler rates + member hotel/city/night table, with airfare qualification `#tb_desc`. Rates attach to the complete stay combination |
| `#tb_hotel .tb_second table` | One row per hotel/stay member. Preserve hotel, city, stated nights and source order; source order is not necessarily travel order |
| `section.others #new_mobile table.othertrip` | Linked future executions of a related trip family; each row owns its own trip ID, date, capacity and money |
| `section.twotables table.othertrip` | Recommendations/other trips; same CSS class as future-execution table, different ownership/meaning |
| `#chiehal-night-picker` | Cultural-event night links; different linked nights are distinct trip IDs, not one variable-date rate unless further evidence establishes it |
| `#information_form`, `#p_select`, `#capacityOption`, `#da_cost` | Registration mode/count/payment preview for the main trip; never use them as a substitute for primary package rates or exact inventory |

Preserve raw group IDs, linked trip IDs, member order, headers/spans, labels, capture time and field provenance. Use a capture-scoped structural ordinal only when a public ID is absent. Do not join page-wide arrays by index, attach all money to the first hotel, or merge departures because their title/location/date looks similar.

### Concrete relationship cases

**Branjestan lake, `33417`:** main variant is چنجه lunch, 1405/07/24, **3,500,000 تومان**, capacity محدود. Related execution `33677` is the **same date** with جوجه lunch and **3,300,000 تومان**; `33676` is another execution on 1405/08/01. IDs, meal variant, dates and rates must remain independent.

**Tabriz/Kandovan/Jolfa, `33612`:** starts 1405/07/21 at 22:30 from `میدان آرژانتین، بالاتر از فروشگاه شهروند`, costs **19,550,000 تومان**. The source distinguishes **one night in the vehicle** from **two nights in the five-star hotel** (`ایل گلی تبریز`). It publishes 3.5 days, four agency meals, traveler-paid meals and a textual single-room supplement of **8,300,000 تومان**. Do not round the duration to four days or convert the supplement into a full independent room price. Shared `Duration.days` only accepts integers; preserve `3.5 روزه` in `original_text`/extra attributes, leaving the integer ambiguous/unknown until a separately specified model change. Half-day events need the same treatment.

**South Africa, `33372`:** within `#tb_hotel`, per-person double room **2,700 USD**, single **3,800 USD**, extra bed **2,600 USD**, child 2–4 without bed **2,000 USD**, each **plus airfare**. Child 0–2 is `امکان ثبت نام نیست`, not a zero rate; preserve boundary ambiguity at age 2. Hotel rows name Radisson Blu Sandton/Johannesburg (1 night), The Sun City (2), Kwa Maritane/Pilanesberg (2), Southern Sun Cape Sun/Cape Town (4). These four members share the package rates. The displayed hotel-row order is the reverse of the principal city itinerary. The chronological principal stays are **کیپ‌تاون ← سان‌سیتی ← پیلانزبرگ ← ژوهانسبورگ**, established by day-program entries, not hotel-row order. Retain all other explicitly visited itinerary locations/activities too, distinguishing excursions from overnight stays and air connections.

Airfare is stated as **approximately 200,000,000 تومان** in `#tb_desc`; headline is “از … تومان + … دلار + هزینه ویزا”. Keep currency components, `from`/indicative precision and separate visa charges. Insurance coverage, suggested personal spending and optional activities are not package rates. Flight routing wording is inconsistent across narrative portions (outbound connection versus return Dubai/Doha alternatives); retain conflict/alternatives. No exact flight number, IATA code, confirmed departure time or airline was evidenced. Do not invent any from route prose.

**Lycia, `33375`:** begins 1405/08/07; airfare **approximately 70,000,000 تومان**, package from **1,000 USD**. Hotel members are Yeniceri City/فتحیه (1), Tonoz Beach/اولودنیز (1), Highclere/فارالیا (1), Belinda/کاش (2), Yonca/آدراسان (1), Falcon/آنتالیا (1). Preserve all six, their own nights and the complete price group. Subtitle “فتحیه، اولودنیز، کاش، آنتالیا” omits intermediate program locations; a title-only route extractor loses evidenced stops.

**Cultural evening, `33617`:** 1405/07/28, half-day, limited, **3,400,000 تومان**. Included **1,500,000 تومان restaurant credit** is a service/allowance, not a second ticket rate. **City walk, `33670`:** 1405/07/21, 15:00, approximate return 18:00, **950,000 تومان**, exact meeting point `ورودی آرامستان دولاب: خ پاسدار گمنام، خ رضائی تاجری`; do not turn a local meeting-point offer into a Tehran airport trip.

## 3. Current availability, dates and locations

Admission should require a completed fresh discovery check, a positively evidenced **offer-owned** current capacity label (`موجود` / `محدود`) and a qualifying non-past year-qualified date, with detail contradictions retained/reconciled. Follow the shared freshness gate and agency confirmation wording. Successful HTTP, a booking-looking link, a sitemap entry, a destination article, or an evergreen route is insufficient.

Expired `31359` explicitly says `تاریخ اجرا یا ثبت‌نام این تور گذشته است` and `این تور برگزار شده است`, with departure **1404/06/18**. It still exposes future/recommended trip links. Those links belong to other IDs and cannot reactivate the expired ID. Empty category text is distinguishable from an error/soft-404; never replace successful membership with a failed refresh.

No sold-out current detail was encountered in this bounded sample. Implement unknown/unsupported status handling and require an observed source example before claiming a particular sold-out selector/label is verified. Passenger-count options (15, or 14 on a foreign sample) are a UI limit, **not proven seat inventory**.

Keep Jalali dates with the explicitly supplied year and conversion provenance. Examples: `1405/07/24 = 2026-10-16`, `1405/08/12 = 2026-11-03`; both are also printed in day-program headings. SEO titles for `33372` and `33375` still say نوروز 1405 despite the current آبان schedule. Prefer current owned schedule facts and flag the title conflict. Preserve local displayed times and approximations; source time text has no explicit UTC offset. A future display policy may use Asia/Tehran for domestic local movement, recorded as an interpretation rather than a source offset. Foreign time “بر اساس ساعت مندرج در بلیط” remains unknown.

Keep meeting address, city, country and airport separately where explicitly evidenced. Do not assign IKA merely because the source says “فرودگاه امام خمینی” without a published code; do not manufacture aliases/coordinates. Ordered visited locations come from source itinerary entries. Hotel display order, marketing titles and connecting flights cannot establish travel chronology. Alternative origins/flight connections remain alternatives.

## 4. Observed requests and safe preview semantics

| Request / action | Observation | Recurring use |
| --- | --- | --- |
| GET current `tourlist.cfm`, `trip.cfm`, destination templates | Anonymous HTML contains sampled rendered dates, capacity, components and prices | Preferred production transport |
| `#listButton`, `#dateButton`, `#aksButton` | CDP switches preloaded groups/date rows/photo cards; no source XHR/fetch | Parse once; no three-view repeated fetches |
| Source season/multi-day anchors | GET navigation with `yseason` / `chandrooze`; compared DOM and anonymous responses | Follow actual links, avoid guessed seasons/page counters |
| English page-2 anchor | GET `en/services.cfm?type=1&id=4&page=2`; changes article links | Follow published pagination; stop on absent next/new links and bounded repetition |
| Public `#p_select` then passenger count | `33417`: online count 1 → 3,500,000 تومان; count 2 → 7,000,000. `33617`: 3,400,000 → 6,800,000. Temporary reservation displays `-`; no source quote request | Evidence of client-side preview, not a dynamic-quote capability |
| International `#p_select` | `33372`/`33375` omit online purchase, expose temporary reservation/settlement; no live flight/hotel result | Keep published rate + quote-required/agency-confirmation qualifications |
| GET `wtourtype.cfm?type=haml&id=3` | Observed popup link for transport definition; anonymous response works | Optional dictionary text, not inventory |
| GET `wreltours.cfm?tid=16834` | “مشاهده سوابق” link; both CDP and anonymous HTTP redirect to soft-404 | Record failure; no archive-completeness claim |
| `trip_order.cfm?id=…` | Registration form POST action, **not submitted** | Booking boundary; exclude crawler |
| `fumost_aj.cfm` | Static scripts reference discount/comment operations, including personal fields; **not invoked** | Exclude; not a public tour-search API |

Static `/includes/ajax.js` and `/includes/common2.js?r=615` were inspected transiently. The latter builds passenger options and computes registration totals; the former supplies AJAX support for unrelated form operations. No headers, cookies, account state, personal inputs or script bodies are retained. API absence is scoped to observed paths/interactions, not a claim that the entire website has no other APIs.

## 5. Future provider blueprint

Open a separate implementation change before coding `travel_crawlers/agencies/dalahoo/`. Proposed components:

- `http.py`: lazy pooled client, GET scope/redirect checks, streaming byte cap, pacing, bounded safe retry/backoff, owned shutdown.
- `extract.py`: semantic DOM groups/headers/spans; classify tour versus visa/service; retain unmapped narrative fields, includes/exclusions, original date/time/money and relationships.
- `normalize.py`: versioned mapping into validated `NormalizedTourBundle`, with explicit unavailable/conflicting fields. Conservative one product per published trip ID initially; do not merge variants into an undocumented family identity.
- `store.py`: isolated raw public observations, captured versions/checksums and a persisted discovery frontier under `agency_data_dir('dalahoo')`; keep raw archive, provider checkpoints and normalized catalog separate.
- `provider.py`: subclass `BaseTravelCrawler`; implement `agency`, honest `capabilities`, `discover_tours`, `collect_tour`, `normalize_tour`; retain base orchestration/validation/checkpoints/events. Add `AgencySpec`/factory only after qualification and acceptance.
- `cli.py`: supported commands with side-effect-free imports/help; truthful run coverage and resumption. Refresh current listing membership atomically after successful classified discovery. Historical sitemap crawl is optional separate scope.

Initial implementation capability candidates: fixed departures, published availability, transport descriptions, room/traveler rates and discount/condition descriptions. **Dynamic quotes are unsupported** from current evidence. Fixed simultaneous hotel components are supported source data; `hotel_options=True` must not imply a source choice of alternatives. English custom itineraries and undated destination plans must not enter the current-offer app by default. Current qualification/shared admission compatibility needs explicit implementation/spec work; this audit alone does not enable Dalahoo.

### Proposed resource bounds, chosen from this workload

The largest complete sampled HTTP HTML was **503,020 decoded bytes**. Start with a 4 MiB streaming cap, bounded HTML nodes/depth and per-field/child limits; fail oversize/unexpected structure rather than silently truncate a successful bundle. The current diagnostic generic tree is bounded at 100,000 nodes / depth 150; extraction must detect saturation, not treat it as complete. Move generic parser ownership into shared core under a separate change if adopted by the provider, instead of importing an agency implementation permanently.

Use a pool of 2 connections, **one active request initially**, ≥0.75 seconds pacing, 30-second requests, at most one safe GET retry with backoff, and an explicit operation budget. Persist the frontier and admit at most 16 pending references; do not spawn a task for all sitemap URLs. Suggested first qualification run: ≤25 detail IDs, ≤60 requests, ≤10 minutes. These are proposed starting bounds, not performance guarantees. A later measured run can revise them.

Refresh the three current categories first; overlapping style/campaign queries are supplementary classification/checks, not 18 full repeated detail crawls. Hash sanitized captures and re-normalize unchanged stored observations offline when parser versions change. Persist every completed unit and leave budget/failure work resumable. Fresh availability still requires source refresh even when old detail content is cached. Retain bounded work batches, and close all owned HTTP/tasks when done. A long-lived client/cache has residual idle memory; do not promise zero RAM.

### Required implementation acceptance cases

1. ABC/registry identity, no imports/help side effects, isolated paths and restart/resume.
2. Native row/card ID agreement, repeated responsive/calendar links and explicit-empty versus soft-404.
3. Tour/service classification despite common `trip.cfm`; expired main offer with current recommended links.
4. `33417` versus same-date `33677` meal/price variant; cultural event service credit versus ticket money.
5. Six-member Lycia and four-member South Africa complete hotel/rate combinations; hotel order versus itinerary chronology; nightly vehicle stays and meal payer spans.
6. Jalali/Gregorian source agreement, stale SEO year, unknown foreign flight time, fractional duration and ambiguous age boundary.
7. Mixed currencies/approximate airfare/optional fees/room supplements, unavailable children, conditional discounts without invented arithmetic.
8. Exact meeting points, every evidenced itinerary stop, alternative/transit routing, no inferred IATA aliases.
9. Response/parser caps, redirect scope, bounded frontier/retries, partial checkpoints and fresh membership staging.
10. Independent CDP comparison of **normalized output** and resource measurements on a bounded qualification crawl before app admission.

## 6. Evidence, reproduction and measured resources

Private ignored diagnostics: `var/health/dalahoo-source-audit/`. Tracked audit tool: `scripts/audit_dalahoo_source.py`. It attaches to the existing loopback Chrome, uses the shared BrowserLane, creates one owned anonymous context/page, closes them and preserves operator tabs. Never start a substitute browser.

```sh
.venv/bin/python scripts/audit_dalahoo_source.py --mode http \
  --url 'https://dalahoo.com/tourlist.cfm?type=1' \
  --url 'https://dalahoo.com/trip.cfm?id=33372' \
  --output var/health/dalahoo-source-audit/recheck-http

.venv/bin/python scripts/audit_dalahoo_source.py --mode browser --preview \
  --url 'https://dalahoo.com/tourlist.cfm?type=1' \
  --url 'https://dalahoo.com/trip.cfm?id=33417' \
  --output var/health/dalahoo-source-audit/recheck-browser
```

`--preview` changes only observed public registration/count and listing-view controls; blocks non-GET requests and the order endpoint, never submits a form. The tool allowlists public initial/redirect templates and parameter names, streams HTTP responses before parsing, caps summaries, and omits form values, banking tables and attributed comment sections. Its per-invocation limits are 80 HTTP requests or 40 browser navigations, 20 minutes, 4 MiB decoded payload, pool 2/active 1, 30-second requests. Global audit counts below were tracked across batches separately.

| Measurement | Actual scope/result |
| --- | --- |
| HTTP work | **71 requests including redirects and 2 failed partial-read exploratory requests**; 69 belong to successful scripted/ancillary probe chains |
| Complete decoded HTTP bodies | **4,905,270 bytes**; excludes incomplete discarded bodies and all browser resources |
| CDP work | **40 page navigations**, one owned page/context at a time; source view/preview controls exercised without booking; operator tabs preserved |
| HTTP batch process peak | Largest recorded reusable HTTP batch VmHWM **65,340 KiB** (~63.8 MiB) |
| Browser audit process peak | **99,988 KiB** (~97.6 MiB), excludes Chrome and Playwright driver |
| Instrumented batch sums | **535.897 seconds** elapsed and **10.183 seconds** Python CPU, across recorded batches; some HTTP/browser batches overlap. Static-script and one ancillary listing probe have request/byte counts but no timing/CPU capture |
| Failures | Three initial screenshot timeouts lost first-pass DOM files; corrected screenshot handling and re-observed all three pages. Four later screenshot timeouts retained valid DOM/network records; those individual preview images remain absent. A self-contended browser-lane attempt was rejected before navigation, then retried sequentially. An ancillary single-read probe returned incomplete bodies; discarded, repeated with bounded streaming |

These measure an **audit process**, not a future production crawler, Chrome's total RSS/CPU, deployment health or exact inventory. Current card counts above are bounded snapshot observations. Screenshots are representative desktop captures, not an exhaustive responsive UI audit. Account-bound price/discount/payment internals and every historical/English page remain outside verified scope.

Verification: 11 focused audit/shared-framework tests passed; isolated baseline ran **298 tests, 297 passed and 1 skipped** (the opt-in Tahagasht browser-parser test). Dalahoo CDP observations were performed separately; the skipped test is not reported as passed. OpenSpec history: `openspec/changes/archive/2026-10-12-audit-dalahoo-source-structure/`.

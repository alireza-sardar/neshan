# Arand Tour crawler

The `arand` provider is registered in the shared crawler registry and emits validated `NormalizedTourBundle`s through `BaseTravelCrawler`. It remains **disabled in the running unified Tours app**. The isolated `$agc-front` preview branch has a source-owned search adapter and enables Arand only when `ARAND_TOURS_PREVIEW=1` is set before process startup. The recurring collector uses public anonymous HTTP; its archive and catalog checkpoints are separate.

## Source and bounded qualification (13 October 2026 UTC)

The developer observed the live home, category, detail and booking-control states through the existing operator Chrome CDP session at `127.0.0.1:9339` (one context; one operator page preserved; only an agent-owned page closed). The category cards were under `#moreInfo .trippack`, the detail identity under `article.tour #top_trip`, dates/prices in `#glance_tour`, ordered days in `.itinerary .eachday`, and registration controls in `#information_form`. The registration action is a POST to `trip_order.cfm?id=<execution id>`; selecting a choice without submitting produced only an ancillary public Snappay GET in the observed sample. No registration was submitted. DOM facts and public HTML agreed for the sampled templates, permitting HTTP collection.

| Primary seed | Source label | Distinct cards | Current after review | Excluded |
| --- | --- | ---: | ---: | ---: |
| `/tourlist.cfm?type=1` | foreign fixed departures | 8 | 7 | 1 duration/stay conflict |
| `/tourlist.cfm?type=2` | domestic multiday | 17 | 17 | 0 |
| `/tourlist.cfm?type=3` | one-day tours and events | 22 | 13 | 9 events, missing programs or date conflict |
| `/tourlist.cfm?type=4` | everyday packages | 71 | 0 | 71 lack a verified selectable date/day program |

The four seeds yielded **118 distinct listing executions**; the one observed `/tourlist.cfm?type=10&id=3` route duplicated the foreign group. All 118 listed details were fetched and normalized in a private catalog. A full `robots.txt`/`sitemap.xml` graph traversal visited 13 declared/indexed map or RSS endpoints: 10 completed and 3 declared aliases returned 404. Parsed URL families comprised 918 tour entries, 683 blog, 256 destination, 4 listing, 3 static and 2 other entries. Tour IDs reconcile as 75 both listed and indexed, 843 sitemap-only and 43 listing-only, yielding 961 distinct candidates. The 843 sitemap-only IDs are archived as `noncurrent` for lack of a fresh primary listing and marked `detail_not_reviewed`; they are **not** a claim of exhaustive detail review.

There were 24 distinct fixed-date program texts in the listed categories. The developer reviewed 20 travel route texts and encoded their exact prose checksums, ordered stops, return and stay groups in `route_reviews.json`. Three workshop/event texts and one empty walking-program template were excluded from travel publication. Identical reviewed prose can support multiple execution IDs, while their dates, rates, capacity and booking controls remain separately owned. A changed prose checksum blocks publication until reviewed. The source's `.daily` prose and walking notes are extracted separately from `.dish` meal/stay rows; the first pass missed prose, so 39 domestic and 8 foreign listed details were recaptured after this correction.

### Traceable examples

The following are public, sanitized evidence pointers. Private raw diagnostics and any registration form values are not required to reproduce the parser decisions.

| Execution | Captured UTC | Evidence and decision |
| --- | --- | --- |
| [9124](https://arandtour.com/tour.cfm?id=9124) | 08:22:48 | `#glance_tour` shows 22 Mehr at 20:00, 8,900,000 toman per person and Argentina Square boarding; `.eachday` visits خور → گرمه → خوربیابانک → روستای مصر → خور → دریاچه نمک خور, with one eco-lodge night in `.dish`; enabled purchase/reservation. Current exact IRR. |
| [9146](https://arandtour.com/tour.cfm?id=9146) | 08:23:02 | 23 Mehr day trip; prose visits شیرگاه → برنجستانک → جنگل‌های هیرکانی and returns to Tehran. The day has no `.dish`, and its transport is a stated tourist bus. Current exact IRR. |
| [9107](https://arandtour.com/tour.cfm?id=9107) | 08:35:13 | Oman fixed date, four nights at `Best Western Premier Muscat`; 40,000,000 toman **plus** USD 490 per person. Two original-currency components, `from`/partial price, never a comparable IRR total. Current with enabled temporary reservation. |
| [9203](https://arandtour.com/tour.cfm?id=9203) | 08:35:14 | Kenya ECO execution; three source-owned two-night hotel categories; quoted IRR, USD and separately stated visa USD components. Istanbul is a flight connection, excluded from itinerary stops. Current with `from`/partial price. |
| [8223](https://arandtour.com/tour.cfm?id=8223) | 08:35:12 | China schedule says 11 nights in the duration line while 12 hotel-night rows appear in `.dish`; route and charges are retained, but `accommodation_night_conflict` prevents publication. |
| [9210](https://arandtour.com/tour.cfm?id=9210) | 08:23:11 | Structured departure and day program say 24 Mehr; page title says 25 Mehr. `conflicting_departure_date` prevents publication. |
| [1031](https://arandtour.com/tour.cfm?id=1031) | 08:17:50 | Everyday package page says “همه روزه”, but the registration form offers no actual date picker or selectable departure. Its broad JSON-LD date window is not bookable timing. Not current. |

At the final private normalization, **37/118** listed bundles were `currently_offered`: 30 exact IRR (17 domestic multiday, 13 day trips) and 7 international `from`/partial mixed-currency quotes. The remaining 81 listed bundles and 843 sitemap-only candidates have explicit noncurrent reasons. A current flag means positive source evidence at that capture time, not guaranteed inventory or final party price.

## Normalization and limits

Exact meeting-point text is retained. A city is added only when it appears in the page's own prose or transport/meeting-point claim; otherwise it stays unknown. Ordered route stops come from a reviewed day program, never from a connecting flight. A named or categorical stay is bound to its own execution and nights; contradictions quarantine the offer. A whole integer day count that agrees with the numbered program takes precedence over a shorter in-destination day phrase, while the source's hotel-night count and original label remain visible. Free prices are zero only when the page says `رایگان`. Mixed currencies and visa charges remain separate decimal components; no FX conversion or complete comparable IRR amount is produced.

The HTTP client allows at most 2 pooled connections and active requests, 0.8-second minimum pacing, 30-second request timeout, 4 MiB per response, 1,500 requests and 3,600 seconds at most. CLI budgets can be lower. Its archive stores bounded extracted public fields, not full pages, form values or cookies; the shared catalog retains normalized evidence. A stale listing (>24 hours), expired departure, sold-out status, disabled booking, unreviewed prose, missing charge basis, absent applicable stay or conflicting date remains noncurrent.
Completed and unavailable sitemap nodes are rechecked after 24 hours; a repeated run within that window refreshes the four primary listings and robots but reuses the map inventory. Failed/pending map nodes remain resumable.

Private reproduction commands (do not point these at the live shared catalog during review):

```sh
.venv/bin/python -m travel_crawlers.agencies.arand.cli crawl --db var/arand-dev/archive.sqlite3 --catalog var/arand-dev/catalog.sqlite3 --max-requests 180 --seconds 360
.venv/bin/python -m travel_crawlers.agencies.arand.cli normalize --db var/arand-dev/archive.sqlite3 --catalog var/arand-dev/catalog.sqlite3 --force-normalize --max-requests 1 --seconds 60
.venv/bin/python -m travel_crawlers.agencies.arand.cli status --db var/arand-dev/archive.sqlite3
```

The full listed-detail pass made 121 HTTP requests, read 6,623,767 response bytes, took 97.249 seconds, used 6.086 process CPU seconds and reached 85,160 kB `VmHWM` in a fresh process. A targeted 39-detail domestic prose recapture made 44 requests, read 2,523,245 bytes, took 35.22 seconds, used 2.1 CPU seconds and reached 84,536 kB `VmHWM`. The eight-detail foreign recapture made 13 requests, read 1,109,429 bytes, took 10.424 seconds, used 0.834 CPU seconds and reached 71,656 kB. The sitemap family backfill made 14 requests in 10.911 seconds and reached 66,892 kB. Final offline normalization saved 118 bundles with zero HTTP requests in 3.007 seconds and 65,320 kB `VmHWM`; a repeat pass skipped all 118 checkpoints in 0.173 seconds. All observed collection runs had peak 1 active request; these CPU/memory figures exclude operator Chrome. Evidence is from the private runs only, not a production service benchmark.

## Integration handoff

The Arand adapter and preview evidence are in the `preview-arand-unified-tours` OpenSpec change. Use a private catalog and `ARAND_TOURS_PREVIEW=1` for the preview runner; never set that flag on the running service as part of this review. Its seven foreign `from` prices retain original IRR and foreign-currency components and never become comparable IRR price filters merely because one component is in IRR. Known visa charges stay outside the per-person base. The registration form is not a live quote API; `live_quote=false`. Source-labelled destination provinces/countries are filter facts distinct from ordered itinerary stops; ambiguous `خراسان` remains unresolved. A public rollout requires separate approval, current source recapture, a matching `offer-search-5` offline rebuild and guarded deployment.

From `.worktrees/arand-unified-preview`, the already prepared private snapshot can be served locally with `ARAND_TOURS_PREVIEW=1 ../../.venv/bin/python scripts/serve_unified_tours_preview.py --catalog var/arand-preview/catalog.sqlite3 --archive ../../var/tahagasht/tahagasht.sqlite3 --port 8791`. Open `http://127.0.0.1:8791/#tours`. The generated preview databases under `var/arand-preview/` are local evidence, not committed catalog data; rebuild them from the source archive before treating this branch as a new snapshot.

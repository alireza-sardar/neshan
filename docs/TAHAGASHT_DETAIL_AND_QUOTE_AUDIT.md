# Tahagasht detail pages and dated inventory

Historical audit: live quotation was not implemented at the time of this report.
The subsequent [live quotes and HTTP collection change](TAHAGASHT_LIVE_QUOTES_AND_EFFICIENCY.md)
documents the implemented scope and fresh verification. Production deployment
is separate from the development checks.

Observed through the existing operator Chrome/CDP on **11 October 2026**. This is a complete audit of the discovered individual URL inventory, plus bounded dated searches. It is not an inventory check for every possible date, party, hotel or flight.

## Coverage and source limitations

The live sitemap contained 340 distinct `/tours/item/` URLs. The union with catalog/archive discovery also contained 340. Every URL was visited, including all 296 catalog detail URLs:

| Outcome | URLs |
| --- | ---: |
| HTTP 200, actual individual detail page | 296 |
| HTTP 200, redirected to a category/search page | 1 |
| HTTP 404 | 43 |
| Unresolved requests | 0 |

The redirect is [the former Taxim Hill item](https://www.tahagasht.com/tours/item/istanbul-online-taxim-hill-hotel), now [the hotel category](https://www.tahagasht.com/tours/taksim-hill-hotel-istanbul). PDF/query variants were excluded. A transient failed page was retried successfully.

Of the 296 actual detail pages, 133 published price rows, 73 published flight tabs and 60 published included services. **None contained the `.online-book-btn` dated purchase control.** Twenty-three had `hotel-price-filter-form`: these filter the advertised hotels by name, stars, services or occupancy; they are not dated inventory searches. Many other detail pages have sparse information or old seasonal/date labels. Unpublished values remain unknown.

The date-selected flow is offered by category search cards, including [domestic tours](https://www.tahagasht.com/tours/inboard-tours) and hotel-specific categories. The archive contains 149 configurations carrying dated package-search flags across 19 exact routes. Hotel tag and expected airline constraints vary by card; a generic route search is not an exact substitute for every card.

## Extraction repairs delivered

The source reuses `.pi-content` under `#tourHotels` and `#tourPlans`. The old parser incorrectly treated program days as hotels. Extraction version **6** now separates the sections and stores ordered daily titles/descriptions in `tour_itinerary_days`. Normalizer **tahagasht-1.10** maps them, with evidence, to the existing app itinerary. Day dates, cities and hotel associations are not inferred from program prose.

Currency may be expressed by `icon-toman` rather than a text paragraph. The parser now uses explicit text/icon evidence and leaves missing or conflicting units unknown. CSS wrapper names do not imply currency. All original amounts, including zero, are preserved. API IRR and advertised toman are kept distinct; normalization multiplies an explicitly evidenced toman amount by ten for IRR.

Results across the 312 existing archived tour-root captures:

| Entity | Before | After |
| --- | ---: | ---: |
| Published price rows | 3,095 | 3,095 |
| Hotel entities | 1,268 | 724 |
| Separate daily program entries | 0 | 544 |
| Flight tabs | 146 | 146 |

Programs occur on 55 pages. There are 2,895 components with toman-icon evidence, 242 dollar components, 70 euro components and 208 components without a known unit. **133 catalog products were reprojected**, with coherent hotel, rate and itinerary associations and normalization checkpoints. Their historical bundles remain archived.

Twelve pages had changed public content: five changed price text and nine changed hotel/program descriptions or links, with two overlapping. Fresh sanitized captures were saved before projecting the changed facts. Source-published large prices were preserved, not heuristically divided. All 296 audited detail pages' title, itinerary summary, info/date labels, inclusions, conditions and price-row text matched the repaired archive. An independent DOM classification pass over all 312 captures found no unclassified `.pi-content` blocks and no hotel/program/price/flight count mismatches.

### Date meaning

A published year-qualified Jalali date can be converted to Gregorian. A seasonal window boundary is not an exact departure. A return date calculated from departure plus nights is an estimate, not a confirmed return flight. Yearless labels do not establish an exact year. The app's **محاسبه شده** label describes derivation; it does not establish present availability. Published flight numbers/times are also source claims until checked against dated inventory.

## Observed dated request chain

Public components `SearchFlightHotel.js`, `FlightHotelResult.js`, `FlightHotelCard.js` and `HotelRooms.js`, and their actual network requests, establish the following chain:

1. A category `.online-book-btn` supplies origin/destination airport or city codes, bilingual locations, `is_all` airport semantics, hotel tag IDs and optional expected airline codes.
2. The modal supplies outward/return dates, room composition and cabin. `SearchFlightHotel` reads `data-unix` from the date inputs and constructs Gregorian dates. The source passes configuration via local storage to a result tab at `/tours/result/<search-id>/<origin>-<destination>/<outward>&<return>/<cabin>-<rooms>-<adults>-<children>`.
3. The result page makes **`POST /api/rest/airhotelsearch`**, with synchronous, reduced-data search configuration. It returns dated flight options and hotel minimum prices.
4. Expanding a hotel's room options makes **`POST /api/rest/hotelrooms`**, supplying that hotel's code and transient context, dates and room composition. This returns room types, meal codes and room-stay prices, or an explicit empty result.

### Combined search payload

Example public inputs for Tehran–Kish, two adults, one room, Economy:

```json
{
  "searchConfig": {"type":"Sync", "reducedDataIndicator":true, "applyTagFilter":true, "tagIds":[1,2]},
  "airLowFareSearchRQ": {
    "cabinPref":["Economy"],
    "originDestinationInformation":[
      {"departureDate":"2026-10-13", "origin":"THR", "destination":"KIH", "originMultiAirport":true, "destinationMultiAirport":true},
      {"departureDate":"2026-10-16", "origin":"KIH", "destination":"THR", "originMultiAirport":true, "destinationMultiAirport":true}
    ],
    "travelers":[{"code":"ADT","quantity":2},{"code":"CHD","quantity":0},{"code":"INF","quantity":0}]
  },
  "hotelAvailRQ": {
    "startDate":"2026-10-13", "endDate":"2026-10-16",
    "city":{"name":"Kish","country":"IR"}, "rateRange":{"minRate":1,"maxRate":5},
    "currency":"IRR", "nationality":"IR", "roomStayCandidates":[{"adults":2}]
  }
}
```

These airport flags are the observed wire values, not defaults to apply to every route. Child ages and traveler categories must follow the selected composition.

Flight records include departure/arrival airport codes and names, date-times, flight number, marketing/operating airline, stops, baggage and fare fields. Quantities/statuses are scoped supplier search facts. Do not invent a timezone when absent. `itinTotalFare` is a party fare; `passengerFares` contains traveler fares. Preserve the returned fare basis and currency.

Hotel search records include `status`, `basicPropertyInfo`, `minPrice`, room-title summaries and sometimes tags. `minPrice` is not a selected room quote; `roomStays` initially may be empty.

### Room payload and semantics

The observed room request supplied `plusFlight: true`, `startDate`, `endDate`, `hotelCodes: [{hotelCode, hotelCodeContext}]`, city/country, star range, IRR, nationality and room-stay candidates. The context is used transiently and redacted from retained evidence. Some source requests omitted the city name but still succeeded using hotel identity.

Room rates bind through `roomTypeCodes` to `roomTypes`, including titles and `mealPlanCode`; `totalPrice` contains the chosen room-stay amount/currency. A returned room option is not a completed reservation. Full cancellation/booking guarantees were not established by this audit. Do not treat HTTP 200 as success without checking the nested result/error and nonempty room stays.

The source card's displayed per-person package price initially uses **hotel amount-after-tax/minimum + flight equivalent fare**, divided by payable passengers and rounded down. Its selected-room branch uses the room's final amount plus the flight equivalent/total fare fallback. The source subtracts children aged two or younger from payable passengers. These display formulas must not be confused with an individual flight fare or an independently confirmed package total. Preserve actual component and party totals; label any derived display amount explicitly.

### Successful template checks

Dates: **13–16 October 2026** (Jalali 1405-07-21 to 1405-07-24), two adults, one room, Economy. Native calendar selection was observed in the earlier trace; the final trace set explicit DOM date inputs read by the source component and verified the actual transmitted dates.

| Template | Exact route/constraint | Combined response | Expanded room response |
| --- | --- | --- | --- |
| Hotel-specific | THR → IST → THR; hotel tag 385 | 53 flights, 1,641 raw hotel entries; UI displayed one room-expansion button | Taxim Hill Hotel, 206 room options |
| Domestic | THR → KIH → THR; tags 1,2 | 14 flights, 26 hotels | First expanded hotel: “There is no result” |
| Airline-specific | THR → SYZ → THR; expected W5 | 21 raw flight options, 71 hotels | First expanded hotel: 2 room options |

Raw hotel/flight counts are not counts of exact matching packages. Hotel suggestion/tag filtering and expected-airline selection happen in the frontend. If the expected airline is absent, the website can substitute another flight and display a warning. A future collector must preserve constraint matches and fallback status rather than describe every raw option as the advertised tour.

**Fresh anonymous HTTP clients, without browser cookies or authorization headers, successfully replayed both endpoints for all three cases.** Room context came from the observed search, not an account. Every request returned HTTP 200; the Kish room result remained empty. Taxim Hill returned 170 room options on replay rather than 206, illustrating that results can change within minutes. These are sampled endpoint contracts, not a guaranteed permanent public API.

Other inspected source constants/components expose separate asynchronous flight search/polling, independent hotel search and group-tour availability endpoints. They were not live-tested for all templates in this audit; the combined flow above did not require polling. Reservation/payment endpoints were not invoked.

## Efficient collection and current app status

**Yes: date-selected flight and room data can be collected with requests only for the tested flows.** A production implementation should:

- Fetch and parse category/detail HTML with a pooled HTTP client where verified; retain selectors and semantic currency evidence as drift indicators.
- Keep fixed-package advertisements separate from date-selected inventory. Not every individual advertisement has a corresponding dated online search configuration.
- Search on demand for an explicit route, dates, cabin, nationality, rooms and child ages. Deduplicate identical query inputs, retaining each card's hotel/airline constraints.
- Fetch room options only for the hotel actually requested. Check nested success/empty results and exact hotel/route/flight constraints. Preserve taxes, currencies, meal plans and traveler/room/party bases.
- Use low bounded concurrency, deadlines, body/record budgets, pacing and short-lived parameter-keyed caches. Revalidate before describing a rate as currently available; do not crawl every possible date combination.
- Treat changed response shapes, missing expected fields, HTML selectors, text/icon units and unexpected fallbacks as extraction-health indicators. Retain sanitized semantic evidence and mark partial/unknown results.

The current app received the repaired **published** data, currency evidence and ordered programs. **Live dated quotes have not been integrated into the production app.** The provider still explicitly reports `live_quote_coverage: unsupported`. This audit did not turn a sampled query into global availability or change category eligibility rules.

## Resource and verification evidence

The full page audit was sequential with one owned tab and pacing. The dated audit used one owned anonymous context on the existing CDP browser, plus a source-created result popup; both were closed. No operator tabs or profile were closed/restarted. The successful final trace observed six browser API calls and six fresh-client replays. Largest sampled combined body was about 1.38 MB; largest room body about 248 KB. Evidence retains shapes/counts and up to three sampled list entries, not full inventories or booking material. An 8 MB retention ceiling is not a guarantee about browser network buffering.

Observed process samples: page-audit Python about 66–95 MB RSS; dated-audit Python about 63 MB and its Playwright driver about 183 MB (0.6% and 2.3% CPU at one sample). Offline projection repair sampled about 87 MB Python RSS and 41% CPU while active. These are snapshots, not peak benchmarks. Existing shared Chrome memory and production app/cache memory were not isolated or measured. The reported `ru_maxrss` inherited a historical high-water mark and is unsuitable for estimating incremental audit RAM.

Owned audit/repair workers exit after work, freeing their process memory; the operator browser and app caches continue to exist. The current production crawler still uses CDP browser fetching and DOM parsing; proving an HTTP path here does not change that runtime automatically.

Evidence under `var/health/tahagasht-all-details/`: inventory, streamed page journal, dated-flow attempts/final trace, changed-pages list, repair ledger, DOM classification and UI verification. Prior calendar/popup trace failures were resolved; they remain documented as attempts. An initial migration verification checksum serialized SQLite row objects incorrectly; it was corrected and the offline projection pass resumed. Original compressed HTML was retained, frontier reset/enqueue was bypassed, and resumed verification passed.

Verification: 40 relevant unit/integration tests; independent classification of 312 archived DOMs; repaired source-text comparison for 296 live detail pages; actual Vietnam projection rendered as 5 hotels and 13 ordered program entries at 320/390/1280 pixels, no overflow or browser errors. The UI check was an isolated fixture using current saved projections, not a claim about deployed authentication. No service restart was needed for catalog data updates.

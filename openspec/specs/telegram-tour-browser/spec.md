# telegram-tour-browser Specification

## Purpose

Browse the saved current Tahagasht catalog with exact filters and complete ordered routes without Maps quota.
## Requirements
### Requirement: Cached authenticated routes
The tour tab SHALL expose authenticated GET /api/tours/meta, CSRF-protected POST /api/tours/search and POST /api/tours/{id} using the saved catalog without starting a crawl or spending Maps quota.

#### Scenario: Exhausted Maps quota
- **WHEN** a user has spent all five Maps turns and opens tours
- **THEN** current catalog browsing remains available

#### Scenario: Deep link
- **WHEN** an authenticated user opens #tours
- **THEN** the tour tab can open directly

### Requirement: Current-only access boundary
Search, facets and direct detail access SHALL enforce current eligibility regardless of legacy include-expired, include-excluded or listing-scope flags.

#### Scenario: Archive reopen attempt
- **WHEN** a caller requests all/unlisted or expired scope
- **THEN** stale/unverified/sold-out records stay hidden

#### Scenario: Inactive ID
- **WHEN** an archived inactive tour ID is requested directly
- **THEN** detail is unavailable

### Requirement: Exact location filters
Legacy v1 origin/destination filters SHALL require normalized equality against supplied city/name/code/bilingual aliases rather than partial-name or inferred country matches. Each offer SHALL match its own identified origin when supplied; only an offer without an identified origin SHALL fall back to the product origin alternatives.

#### Scenario: Exact alias
- **WHEN** a source location publishes Beijing and پکن aliases
- **THEN** either exact alias can match

#### Scenario: Partial destination
- **WHEN** only part of a location name is submitted
- **THEN** it does not match an exact destination filter

#### Scenario: Alternative origin ownership
- **WHEN** a product offers Tehran and Tabriz departures and its bus nine-night offer belongs to Tabriz
- **THEN** a Tehran bus nine-night query does not match that offer

#### Scenario: Originless offer fallback
- **WHEN** an offer has no identified origin and its product publishes Tehran as an origin
- **THEN** the exact Tehran alias can match that offer without inventing offer ownership

### Requirement: Coherent offer browsing
Text, origin, duration, exact departure, hotel, stars, meal, transport and price filters SHALL retain only same-offer matches and identify matching offers separately from other current detail choices. Origin-filtered search prices, price bounds/sorting and schedules SHALL use only matching-origin offers. Details SHALL retain alternative choices only within the requested origin, including their associated dates and entity references. Card/detail origin alternatives and origin facets SHALL reflect eligible offer-owned origins or their product fallback, without exposing an unrelated owned origin as part of the selected trip.

#### Scenario: Dubai four nights five stars BB
- **WHEN** a query combines these requirements
- **THEN** a card matches only if one current associated offer satisfies all of them

#### Scenario: Origin-specific price and schedule
- **WHEN** Tehran and Tabriz offers have different rates and specified departures
- **THEN** filtering Tehran uses only the Tehran offers for price limits, sorting, returned prices and dates, and detail excludes Tabriz-owned choices

#### Scenario: Origin facets and single-origin regression
- **WHEN** an eligible product has one owned origin or originless offers with product alternatives
- **THEN** origin facets use those effective alternatives and existing single-origin results retain their rates and dates

### Requirement: Comparable published prices
Legacy v1 price filters SHALL use complete known single-currency adult per-person double-room components, displaying IRR in toman and never using mixed/incomplete currency amounts as a comparable single price.

#### Scenario: Mixed currency no price filter
- **WHEN** an offer has EUR and unpriced flight components
- **THEN** it can remain visible with confirmation/price context

#### Scenario: Toman limit
- **WHEN** an IRR rate is filtered against a toman amount
- **THEN** the comparison divides IRR by ten

#### Scenario: Uncomparable sorted rate
- **WHEN** price order includes missing or mixed amounts
- **THEN** uncomparable rates follow comparable ones

### Requirement: All ordered route stops
Cards and details SHALL show every explicitly ordered destination stop with arrows in source order, retaining alternative origins separately and adding only explicit return destinations.

#### Scenario: China route in RTL
- **WHEN** the route is Tehran, Beijing, Zhangjiajie, Hangzhou, Shanghai
- **THEN** the Persian UI displays تهران ← پکن ← ژانگجیاجی ← هانگژو ← شانگهای

#### Scenario: Unknown order
- **WHEN** only an unordered hotel-city fallback exists
- **THEN** the UI does not present it as a confirmed ordered itinerary

### Requirement: Pagination and sort controls
Legacy v1 tour browsing SHALL default to 20 cards per page with a server maximum of 50 and support title, newest, departure, price ascending/descending and stars sorts.

#### Scenario: Next page
- **WHEN** a user requests the next offset
- **THEN** the response retains total/offset/limit metadata and returns the corresponding matches

### Requirement: Source facts and private boundary
Details SHALL show supplied domain facts and appropriately labelled package/listing links while omitting raw payloads, filesystem paths, archive exports and missing/filler fields.

#### Scenario: Listing-only offer
- **WHEN** no direct package URL exists but a source category listing does
- **THEN** the listing link remains available with its distinct label

#### Scenario: Explicit zero or negative fact
- **WHEN** a meaningful zero price or false attribute is supplied
- **THEN** it remains distinguishable from missing data

### Requirement: Cache invalidation
Catalog views SHALL invalidate on database/WAL changes and advancing freshness time so expired evidence cannot remain visible indefinitely.

#### Scenario: No database write but age advances
- **WHEN** listing evidence crosses the 24-hour freshness limit
- **THEN** current search/facets stop admitting it

### Requirement: Clear date provenance labels
Tour details SHALL distinguish converted source calendar dates, derived published-window boundaries and return estimates based on nights. They SHALL retain unique original schedule text and avoid describing estimates or window boundaries as confirmed flight dates.

#### Scenario: Explicit Jalali departure
- **WHEN** a departure date was converted from a valid year-qualified Jalali source date
- **THEN** the displayed departure identifies the calendar conversion and the original schedule is available

#### Scenario: Estimated return
- **WHEN** a return was computed from the departure plus published nights
- **THEN** the displayed return says it is an estimate based on nights and does not confirm flight timing

#### Scenario: Published seasonal window
- **WHEN** dates were derived as endpoints of a published month or season
- **THEN** they appear as window boundaries and are not presented as exact departure dates

#### Scenario: Unknown date mechanism
- **WHEN** a derived date has no recognized conversion method or only yearless source text exists
- **THEN** the UI uses cautious source-derived wording or original text without implying a validated calendar conversion

### Requirement: Nonredundant duration summaries
The general trip summary SHALL omit unnamed variant durations equal to the main duration and show each remaining distinct name/duration fact once, preserving named options, genuinely different durations and all hotel/offer associations.

#### Scenario: Kusadasi hotel variants
- **WHEN** ten unnamed hotel variants share the main six-night/seven-day duration
- **THEN** the general trip summary shows that duration once and hotel/price choices remain available

#### Scenario: Different duration option
- **WHEN** a variant has a different duration or a meaningful name
- **THEN** its distinct summary fact remains visible without duplicate identical labels

#### Scenario: Equivalent localized text
- **WHEN** repeated duration facts differ only in Persian/Arabic digits or whitespace
- **THEN** those equivalent facts are deduplicated

### Requirement: Stable hotel star ratings
Tour cards and hotel detail headings SHALL display known hotel star counts in Persian digits beside a consistently aligned star symbol. Each number/star pair SHALL retain its visual order and stay together when surrounding hotel names mix RTL/LTR text or wrap. Rating values, name spelling and associated choices SHALL remain unchanged, and an accessible Persian rating label SHALL be available.

#### Scenario: English and Persian hotel names
- **WHEN** a card or detail shows English, Persian or mixed-language hotel names with known stars
- **THEN** each Persian count and its star stay adjacent in the same visual order, independent of name direction

#### Scenario: Narrow screen wrapping
- **WHEN** long hotel names wrap on a narrow mobile screen
- **THEN** the complete number/star pair remains on one line without horizontal overflow

#### Scenario: Unknown and zero rating
- **WHEN** a hotel's stars are absent or explicitly zero
- **THEN** absent stars are omitted and a supplied zero remains distinct from missing data

### Requirement: Mixed-direction tour text fidelity
Tour descriptions, ordered/unordered list items and structured facts SHALL retain original logical text and source order while isolating Latin phrases and numeric expressions in the RTL interface. List markers SHALL align on the RTL side and text SHALL wrap without horizontal overflow or treating source text as HTML.

#### Scenario: Hotel introduction with rates
- **WHEN** a description combines a Latin hotel name or meal code with Persian words, dates and slash/comma-separated numbers
- **THEN** Latin phrases and numeric expressions retain their internal order within correctly aligned RTL text

#### Scenario: Mixed list items and literal markup
- **WHEN** an ordered or unordered item mixes Persian, English, numbers and HTML-like source text
- **THEN** the item order and literal text remain intact, markers appear on the RTL side and no source markup executes

### Requirement: Explained hotel rate choices
Each price choice SHALL identify its evidenced hotel/stays and available meal/night context, explain known traveler/room/bed/age and charge-basis facts, and retain original row text access. Unbound advertisements SHALL explicitly state that a hotel/room is not specified. Missing facts SHALL not be guessed; explicitly unpriced meaningful source rows SHALL request confirmation instead of presenting a numeric amount.

#### Scenario: Different hotels and room rates
- **WHEN** hotels A and B each publish double/single-room or child rates
- **THEN** their tables appear under their own hotel headings, with per-person/per-room basis distinguished and no cross-hotel association

#### Scenario: Unbound starting price
- **WHEN** a category advertisement has no accommodation association
- **THEN** it is labelled as an advertised rate without a specified hotel/room, not as another hotel package

#### Scenario: Unknown or partially priced row
- **WHEN** a meaningful source row is explicitly unpriced or has partial/mixed components
- **THEN** its uncertainty is stated without a fabricated total and original rate text remains accessible

#### Scenario: Multi-city accommodation choice
- **WHEN** a rate belongs to an evidenced hotel combination across several cities
- **THEN** its table identifies every hotel in source order with arrows and each supplied city, stars and meal/night context

### Requirement: Category advertisement provenance
Unbound category advertisements SHALL identify themselves as category observations of the package, display the original price label and evidenced currency, and link to their originating category page. The app SHALL not imply that repeated category occurrences represent different hotels or confirmed inventory. Category observations SHALL use an advertisement heading distinct from unresolved detail hotel rates, retaining explicit unknown hotel/room and traveler context.

#### Scenario: Three Kusadasi category pages
- **WHEN** the same starting-price advertisement was captured on Kusadasi, Turkey and outbound-tour pages
- **THEN** each displayed occurrence identifies its category provenance and starting-price label without inventing a hotel or per-person/per-room basis

#### Scenario: Detail table and category advertisements
- **WHEN** a package has a hotel-bound detail table and repeated unbound category starting prices
- **THEN** the detail identifies its hotels and each category price is clearly identified as an advertisement, without implying a failed hotel extraction

### Requirement: Authenticated date-selected live quotes
The tour detail UI SHALL expose supported source online quotation through an authenticated CSRF-protected route, accepting explicit dates, origin and room travelers without consuming Maps quota. It SHALL distinguish live results from published prices and display exact flight route/timing, hotel, room, meal, monetary basis, query dates/party, freshness, partial/error state and confirmation requirements when evidenced. Current eligibility SHALL also protect direct quote requests; unsupported tours SHALL have an informative explanation. Live flight datetimes SHALL use Persian digits, Jalali dates and 24-hour clocks with an explicit source-time policy independent of browser timezone. Offset-free source flight values SHALL retain their civil date/time with timezone uncertainty stated; explicit source offsets SHALL remain visible. Observation expiry SHALL use labelled Tehran time. Flight routes and select labels SHALL isolate mixed-direction fragments while preserving exact endpoints and source leg order. Unranked room facts SHALL omit empty entries and consolidate identical descriptions only with their occurrence count, preserving room multiplicity and distinct offers.

#### Scenario: Request live rooms and flights
- **WHEN** a signed-in user selects dates and a supported party for a current online tour
- **THEN** the app returns its associated bounded live results and Maps quota remains unchanged

#### Scenario: Stale or unauthorized quote request
- **WHEN** a caller lacks authentication/CSRF or requests an inactive tour
- **THEN** live collection is not started

#### Scenario: Incomplete price or unavailable room
- **WHEN** results contain only partial price components or no rooms
- **THEN** the UI states the limitation and does not display a fabricated payable package total

#### Scenario: RTL quote facts
- **WHEN** live facts mix Persian, Latin hotel/flight names, codes, times and amounts
- **THEN** original logical order and numeric expressions remain isolated and readable at mobile widths

#### Scenario: Source civil flight times
- **WHEN** the source returns offset-free departure 2026-10-14T18:00:00 and arrival 2026-10-14T20:25:00
- **THEN** cards and flight options show Jalali date ۲۲ مهر ۱۴۰۵ with clocks ۱۸:۰۰ and ۲۰:۲۵ regardless of browser timezone and state that the source timezone is unspecified

#### Scenario: Offset and expiry clocks
- **WHEN** flight values carry explicit offsets and quote expiry is an offset-bearing instant
- **THEN** flight values retain their stated clock and offset, and expiry is rendered with a Jalali date and time explicitly labelled Tehran

#### Scenario: Unranked repeated rooms
- **WHEN** one offer contains two identical named room/meal occurrences and an empty room fact
- **THEN** one unordered descriptive row shows the two-room count, no empty row or ordinal marker appears, and prices, allocations and separate offers remain unchanged

#### Scenario: Missing or invalid datetime
- **WHEN** a live flight lacks a valid departure or arrival datetime
- **THEN** that time is omitted without raw invalid values, null/undefined text or empty separators, while other evidenced flight facts remain visible

### Requirement: Additive unified v2 search API
Authenticated v2 meta and places GET routes and CSRF-protected search/detail POST routes SHALL expose only eligible Tahagasht and Dalahoo offers without crawl work or Maps quota. Agency SHALL be a multi-select filter. Meta SHALL carry agency counts/freshness/capabilities and offer facets; places SHALL match canonical names/aliases with current counts and optional empty places. Search SHALL return safe offer facts, matched/unknown score, contextual facets, normalized request echo, agency warnings, total and versioned cursors. Detail SHALL preserve existing facts and all current departures with offer-shaped choices and valid preselection. V2 agency name_fa SHALL use the same Persian display name in meta, search and detail. Existing v1 and quote contracts SHALL remain unchanged.

Contextual facets SHALL retain every useful reviewed option with zero counts where applicable and four availability choices. V2 places and place facets SHALL publish `name_fa` only when it is a reviewed Persian-script label without Latin fallback. For a same-country province and city with the same canonical Persian or English name and identical sets of currently eligible destination offers, they SHALL publish only the city; if the sets differ, both reviewed choices SHALL remain. Hidden place IDs SHALL remain valid exact filter identifiers. Detail SHALL supply safe offer-owned quote inputs and consolidate identical source presentations while retaining their offer IDs. Places SHALL handle unresolved parents. For a foreign place with an evidenced country_code, parent_name_fa SHALL be that country’s Persian registry name when available, otherwise null; an English region or city name SHALL NOT be used as its parent. Incompatible projections SHALL produce a typed rebuild-needed error. TELEGRAM_TOURS_V2_ENABLED SHALL default false and gate v2 with bootstrap feature metadata while preserving v1.

#### Scenario: Multi-agency search
- **WHEN** agency_ids is empty
- **THEN** all eligible Tahagasht and Dalahoo offers can match while Hipersia remains excluded

#### Scenario: Contextual facet
- **WHEN** destination and transport filters are active
- **THEN** each facet is counted under the other active filters rather than its own filter

#### Scenario: Private or unauthenticated access
- **WHEN** a caller lacks authentication or POST CSRF
- **THEN** access is rejected and no raw source, cookie or private payload is exposed

#### Scenario: Detail departure selection
- **WHEN** a fixed-date product detail is opened with an offer choice
- **THEN** all its current applicable departures remain selectable and the preselected offer belongs to this product

#### Scenario: V1 compatibility
- **WHEN** the existing v1 routes or quote endpoint are called
- **THEN** their request and response meanings remain unchanged

#### Scenario: Persian agency metadata
- **WHEN** a source bundle has a bilingual or English fallback agency name
- **THEN** v2 search/detail and meta use the same reviewed Persian name_fa without modifying the stored bundle

#### Scenario: Zero-count choices and availability
- **WHEN** other active filters remove all offers for a current facet option
- **THEN** its option remains with count zero and availability has available, limited, sold_out and unknown options

#### Scenario: Offer-owned live quote inputs
- **WHEN** a current Tahagasht offer supports date-selected quoting
- **THEN** detail supplies safe source origin choices and request constraints for that offer without reusing a published accommodation identifier as live inventory

#### Scenario: Opt-in rollout
- **WHEN** TELEGRAM_TOURS_V2_ENABLED is absent or false
- **THEN** authenticated v2 routes return 503 with tours_v2_disabled, the bootstrap reports v2 disabled, and v1 remains available

#### Scenario: Parentless place autocomplete
- **WHEN** a matching canonical place has no country or parent code
- **THEN** places returns it with parent_name_fa null instead of failing

#### Scenario: Every known facet choice
- **WHEN** a reviewed, nonduplicative known location, transport, trip kind, duration or availability option has no matching current offer under the other filters
- **THEN** its facet count is zero and the option remains present

#### Scenario: Duplicate source presentation
- **WHEN** multiple Tahagasht category cards have the same source item identity and equivalent offer facts
- **THEN** detail presents one choice with all source offer IDs preserved, while distinct variants remain separate

#### Scenario: Incompatible search projection
- **WHEN** the indexed projection version differs from the reader
- **THEN** v2 returns a typed temporary error requiring an explicit rebuild and v1 remains available

#### Scenario: Foreign place parent in Persian
- **WHEN** a foreign city or region has a reviewed country_code mapping with a Persian country name
- **THEN** places returns that country name as parent_name_fa, even if its region has an English name

#### Scenario: Missing Persian country parent
- **WHEN** a foreign place has no reviewed country mapping or the mapping lacks a Persian name
- **THEN** parent_name_fa is null rather than a Latin region or the city’s English name

#### Scenario: Unreviewed Latin place label
- **WHEN** a canonical province has only a Latin `name_fa` fallback
- **THEN** v2 places and place facets omit it while its registry identity and exact filter semantics remain available

#### Scenario: Equivalent same-name province and city
- **WHEN** a same-country province and city share a canonical name and exactly the same current eligible destination offer IDs
- **THEN** v2 places and destination facets expose the city alone, including when both counts are zero

#### Scenario: Distinct same-name province and city
- **WHEN** a same-name province and city have different current eligible destination offer sets
- **THEN** v2 places and destination facets retain both reviewed choices with their respective counts


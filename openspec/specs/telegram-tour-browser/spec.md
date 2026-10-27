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
The legacy authenticated CSRF-protected quote route MAY remain available for non-Mini-App compatibility, with its existing eligibility, bounds, evidence and response semantics. The Mini App SHALL NOT expose, preload or invoke this route. Its Tours details SHALL use periodically cached normalized facts, observation time and the public source link instead. Unsupported or uncaptured combinations SHALL remain explicit rather than triggering source collection.

#### Scenario: Request live rooms and flights
- **WHEN** an authorized non-Mini-App API client explicitly calls the legacy quote route for a current supported tour
- **THEN** the route retains its bounded response contract and Maps quota remains unchanged

#### Scenario: Stale or unauthorized quote request
- **WHEN** a caller lacks authentication/CSRF or requests an inactive tour
- **THEN** live collection is not started

#### Scenario: Incomplete price or unavailable room
- **WHEN** a legacy quote result contains only partial price components or no rooms
- **THEN** its response does not fabricate a payable package total

#### Scenario: RTL quote facts
- **WHEN** a legacy quote response mixes Persian, Latin hotel/flight names, codes, times and amounts
- **THEN** its logical order and numeric expressions remain available for compatible non-Mini-App clients

#### Scenario: Source civil flight times
- **WHEN** the legacy source returns offset-free departure 2026-10-14T18:00:00 and arrival 2026-10-14T20:25:00
- **THEN** the response retains the civil values and timezone uncertainty without browser-timezone reinterpretation

#### Scenario: Offset and expiry clocks
- **WHEN** legacy flight values carry explicit offsets and quote expiry is an offset-bearing instant
- **THEN** the response retains those source offsets and expiry instant

#### Scenario: Unranked repeated rooms
- **WHEN** one legacy quote offer contains two identical named room/meal occurrences and an empty room fact
- **THEN** the response preserves room multiplicity and distinct offers while omitting empty facts

#### Scenario: Missing or invalid datetime
- **WHEN** a legacy live flight lacks a valid departure or arrival datetime
- **THEN** that time is omitted without raw invalid values while other evidenced response facts remain available

### Requirement: Additive unified v2 search API
Authenticated v2 meta and places GET routes and CSRF-protected search/detail POST routes SHALL expose only eligible offers from Tours-enabled registered agencies without crawl work or Maps quota. Agency SHALL be a multi-select filter. Meta SHALL carry agency counts/freshness/capabilities and offer facets; places SHALL match canonical names/aliases with current counts and optional empty places. Search SHALL return safe offer facts, matched/unknown score, contextual facets, normalized request echo, agency warnings, total and versioned cursors. Detail SHALL preserve existing facts and all current departures with offer-shaped choices and valid preselection. V2 agency name_fa SHALL use the same Persian display name in meta, search and detail. Agency IDs SHALL be validated against the enabled registry at request time, with unknown or disabled IDs rejected as a validation error. Registered enabled agencies with no projected rows SHALL appear in meta with zero counts and an unavailable warning; a failed agency SHALL NOT block healthy ones. Existing v1 and quote contracts SHALL remain unchanged.

Contextual facets SHALL retain every useful reviewed option with zero counts where applicable and four availability choices. V2 places and place facets SHALL publish `name_fa` only when it is a reviewed Persian-script label without Latin fallback. For a same-country province and city with the same canonical Persian or English name and identical sets of currently eligible destination offers, they SHALL publish only the city; if the sets differ, both reviewed choices SHALL remain. Hidden place IDs SHALL remain valid exact filter identifiers. Detail SHALL supply safe offer-owned quote inputs and consolidate identical source presentations while retaining their offer IDs. Places SHALL handle unresolved parents. For a foreign place with an evidenced country_code, parent_name_fa SHALL be that country’s Persian registry name when available, otherwise null; an English region or city name SHALL NOT be used as its parent. Incompatible projections SHALL produce a typed rebuild-needed error. TELEGRAM_TOURS_V2_ENABLED SHALL default false and gate v2 with bootstrap feature metadata while preserving v1.

#### Scenario: Multi-agency search
- **WHEN** agency_ids is empty
- **THEN** all eligible offers from Tours-enabled registered agencies can match while registered but disabled agencies remain excluded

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

#### Scenario: Third registered agency
- **WHEN** a third Tours-enabled agency with current projected offers is registered
- **THEN** its Persian name, capabilities, counts and offer facts appear in meta, facets and agency-filtered search

#### Scenario: Invalid or disabled agency filter
- **WHEN** agency_ids contains an unknown or Tours-disabled slug
- **THEN** the v2 request returns a clear 422 validation error

#### Scenario: Registered agency without projection
- **WHEN** a Tours-enabled agency has no projected offers or its refresh fails
- **THEN** meta reports zero current offers and a typed agency warning while other agencies remain available

### Requirement: Unified offer search preview
The isolated Tours preview SHALL display Tahagasht and Dalahoo offers in one search surface, with agency as a multi-select filter. It SHALL use v2-shaped meta, places, search and detail responses through a swappable mock/real adapter and SHALL preserve the existing Maps shell.

#### Scenario: Agency selection
- **WHEN** a user selects either agency or both
- **THEN** one results list displays matching offer-level cards with agency labels, without agency tabs

#### Scenario: Unknown source fact
- **WHEN** an offer lacks an evidenced origin city, date, hotel or comparable price
- **THEN** the preview displays the supplied fact or an explicit unknown/quote label without inventing a city, date, hotel or converted price

#### Scenario: Unknown versus on-request date
- **WHEN** an offer has `date.kind=unknown`
- **THEN** its card reads «تاریخ نامشخص» with a compact «؟ تاریخ» explanation, never «تاریخ دلخواه»

### Requirement: Accessible filter workflow
The preview SHALL provide destination autocomplete, origin and date controls, quick trip-kind/agency chips, contextual advanced facets, active-filter removal, strict/relaxed matching, sort and sharable filter state. Inputs and controls SHALL have accessible labels, keyboard focus and mobile touch targets.

#### Scenario: Contextual option with zero count
- **WHEN** a facet option has zero matching offers
- **THEN** it remains visible, disabled, with its count and an explanation

#### Scenario: Restored search
- **WHEN** the preview is reopened from its filter-state URL hash
- **THEN** the controls and search restore those filters without including private data

#### Scenario: Empty destination and origin focus
- **WHEN** a user focuses either empty location field
- **THEN** a counted suggestion panel opens immediately; destination choices are grouped «خارجی» and «داخلی» with popular country/city choices before provinces, while origin shows popular cities first

#### Scenario: Compact picker presentation
- **WHEN** the destination or origin suggestion panel opens
- **THEN** one scrollable list with sticky destination group headings presents complete touch-sized rows, the field shows one focus ring, and its labelled icon button sits within the same field treatment

#### Scenario: Persian destination parent
- **WHEN** the user types «استانبول» against the committed Persian `/places` response
- **THEN** the suggestion identifies «ترکیه» as its parent rather than a Latin or duplicate destination label

#### Scenario: Reviewed destination options
- **WHEN** the committed v2 backend removes an unreviewed Latin-only place or a same-name province duplicate from its public facets
- **THEN** the preview's popular destination picker uses those returned choices without restoring the removed option

#### Scenario: Browse all and typed destination
- **WHEN** a user opens «همه مقصدها…» or types in the destination field
- **THEN** the full searchable list or the live `/places` autocomplete offers source-backed locations; an unmatched query explains that no result was found and suggests browsing the full list

#### Scenario: Picker selection and keyboard
- **WHEN** a location is selected, removed, or navigated by keyboard
- **THEN** the field shows a removable selected chip, the exact filter ID changes accordingly, and combobox expanded/active state, Arrow keys, Enter, Escape and outside-tap closure behave consistently with at least 44 px options

#### Scenario: Night-range examples
- **WHEN** the advanced filter sheet opens with empty minimum and maximum nights
- **THEN** the fields retain their distinct labels and show Persian-digit examples of ۱ and ۱۲ respectively, without applying either value as a filter

#### Scenario: Conversational preview heading
- **WHEN** the unified Tours preview opens
- **THEN** its hero heading reads «سفر بعدی از همین‌جا شروع می‌شه!»

### Requirement: Explainable offer cards and details
Offer cards SHALL identify agency, trip kind, ordered route or meeting point, date kind, duration, transport, price kind/basis, availability, match/unknown reasons and freshness. Details SHALL preserve applicable cached offer choices, itinerary, hotels and services when supplied, SHALL show observation time and a public source-confirmation link, and SHALL NOT expose interaction-time agency quotation. Itinerary descriptions SHALL show source-preserved line breaks without flattening separate day fragments into a single sentence. Image visibility SHALL be based only on image presence and `image.generic`, regardless of agency identity. A current offer with agency-declared registration-channel evidence SHALL display a channel-kind confirmation label from generic offer data; no agency-specific UI branch or private contact identifier SHALL be required.

#### Scenario: Relaxed match with unknown stars
- **WHEN** a relaxed result has unknown stars
- **THEN** its card explains that the agency did not publish that filter fact

#### Scenario: Long route
- **WHEN** a route has more than the compact card can show
- **THEN** the complete evidenced source order remains available through an expansion control

#### Scenario: Generic or missing image
- **WHEN** an offer image is missing or explicitly marked generic
- **THEN** the card omits the image region; otherwise a lazy-loaded 16:9 thumbnail no taller than 140 px is shown

#### Scenario: Image policy independent of agency
- **WHEN** two offers from different agencies have image URLs with the same `image.generic` value
- **THEN** both cards apply the same image visibility rule without inspecting agency IDs

#### Scenario: Indistinguishable detail choices
- **WHEN** multiple offers of a tour have the same displayed distinguishing facts
- **THEN** the detail shows one choice and explains that the similar options need inquiry, while distinct offers remain separately selectable

#### Scenario: Cached source confirmation
- **WHEN** a detail has a cached price, capacity or unknown fact
- **THEN** it shows the observation time when available and directs the user to the public source link for confirmation without offering an immediate quote

#### Scenario: Bounded mobile option sheet
- **WHEN** a progressive option detail opens at a 320 or 390 pixel viewport
- **THEN** the sheet covers the page, locks background scrolling and has no horizontal overflow
- **AND** long RTL, Latin and numeric facts wrap within the sheet rather than shifting or clipping it
- **AND** automated light and dark checks observe the document scroll width equal to its client width with the traveler calculator populated

#### Scenario: Compact option summary
- **WHEN** a card has multiple dates and accommodations
- **THEN** it shows separate date and hotel summary chips with complete labels
- **AND** unrated accommodations do not create a zero-star range
- **AND** matched-option counts appear only when an active filter narrowed that card

#### Scenario: Human-readable accommodation and transport facts
- **WHEN** cached accommodation facts contain a known board code or a zero/unknown star value
- **THEN** the board is shown with its Persian label and zero/unknown stars are omitted
- **AND** an outbound/return section is omitted when it has no displayable transport fact

#### Scenario: Compact selected-price action
- **WHEN** the selected option bar is shown on a narrow viewport
- **THEN** its price and price-kind use a compact two-line block while the source CTA retains a stable usable width

#### Scenario: Date-axis labels and scrolling
- **WHEN** the option browser shows month and departure choices
- **THEN** the current Jalali year is omitted from month chips and any other year uses ungrouped Persian digits
- **AND** each date with an evidenced display price shows its compact minimum indicative/from amount instead of quote-required copy
- **AND** the dialog is the only vertical scroll area while date and month strips may scroll horizontally

#### Scenario: Multi-line daily description
- **WHEN** a detail response provides newline-separated evidenced daily fragments
- **THEN** the detail shows those fragments on separate lines in their original order

#### Scenario: Telegram registration needs confirmation
- **WHEN** an offer states `booking.method=agency_registration_channel`, `channel=telegram` and `requires_confirmation=true`
- **THEN** the card and detail show «ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت» without claiming confirmed inventory or exposing a contact identifier

### Requirement: Recoverable unified search states
The preview SHALL show delayed-load skeletons, empty-result filter removal, dismissible agency warnings, network retry, catalog-version refresh and cursor pagination. Closing details or using Telegram BackButton SHALL preserve scroll and filter state.

#### Scenario: Catalog version changes during pagination
- **WHEN** a cursor request receives 409
- **THEN** the user sees a refreshed-results message and can restart the search without mixing pages

#### Scenario: Projection rebuild required
- **WHEN** v2 returns 503 with `code=projection_rebuild_needed`
- **THEN** the preview says «در حال به‌روزرسانی نتایج» and offers retry without presenting stale cards as current

#### Scenario: Partial agency failure
- **WHEN** one agency is unavailable or stale but another returns offers
- **THEN** available offers remain visible with a named dismissible warning

### Requirement: Reviewable compact mobile search and calendar
The preview SHALL keep search controls reachable without obscuring results, show a compact search summary while scrolling, and collect dates in a Saturday-first Jalali range picker while sending valid ISO dates to the API. It SHALL reject impossible Gregorian or Jalali dates rather than rolling them into a different date. Its theme SHALL follow Telegram's explicit scheme first and the device preference otherwise.

#### Scenario: Mobile scroll
- **WHEN** results are scrolled on a narrow screen
- **THEN** only a summary bar no taller than 56 px and quick chips may remain sticky, without covering cards

#### Scenario: Date selection
- **WHEN** the user picks a Jalali range or quick date chip
- **THEN** Persian calendar dates are displayed and corresponding ISO dates are submitted

#### Scenario: Date conversion and restored state
- **WHEN** a valid ISO date crosses a Gregorian or Jalali month/year boundary, including leap Esfand
- **THEN** converting ISO to Jalali and back preserves that exact date; an impossible date in a restored hash is rejected before display or submission

#### Scenario: Compact RTL date summary
- **WHEN** a selected date appears beside destination and filter-count text in the compact bar
- **THEN** its Jalali day, month and year remain visually distinct from separators and neighboring numbers

#### Scenario: Empty date control
- **WHEN** no date range has been selected
- **THEN** the date field has no duplicate «تاریخ دلخواه» helper below it, while the on-request checkbox remains labelled

### Requirement: Concise truthful offer presentation
The preview SHALL render only evidenced route nodes, compact unknown facts, meaningful duration and availability labels, and one compact card per agency-owned travel family. A family MAY relate several bounded catalog products, dates, hotels, stays, room/rate choices and prices, but SHALL NOT cross agencies, origins, routes, programs or incompatible stay semantics. The card SHALL summarize available axes with counts instead of enumerating every option. Detail SHALL select dependent options dynamically: a date selection exposes only hotels/rates owned by offers available on that date, and a hotel/rate selection shows only that selected offer's accommodation, room and price facts. Every displayed combination SHALL resolve to one current owned offer; values from different offers SHALL NOT be combined. Families without multiple axes retain the compact simple-choice behavior. When an offer's partial base has no single-currency `price.original` but has sourced `price.components`, cards and details SHALL display those components in their original currencies without summing unlike currencies or calling them a payable total. Mixed components SHALL use one deterministic display order—IRR/toman, then USD, then EUR, then any future currency code—on cards, choices, summaries and other formatted price labels. Known mandatory `additional_costs` SHALL be labelled separately, and missing or malformed amounts SHALL never render as `undefined`, `null`, an invented zero or a separator glyph without adjacent content. Distinct choices SHALL show a source-owned rate, room, hotel, board or basis label when that fact distinguishes them; truly identical choices MAY collapse, and no difference SHALL be invented. Customer-facing labels SHALL use semantic Persian text rather than raw source API field names. Titles and compact routes SHALL use canonical normalized place names, while exact source labels remain provenance. A registration-channel card SHALL show its capacity-confirmation message once. A compact route SHALL collapse only consecutive identical display names, while the expanded route and data SHALL retain all source-owned stops. The agency count beside search results SHALL count only agencies with positive family-card counts under the current filters. Matched filter badges SHALL use readable Persian labels for generic match keys, including a text search, rather than exposing internal key names.

#### Scenario: Unknown origin with meeting point
- **WHEN** an offer has no origin city and its only stop equals its meeting point
- **THEN** the route omits that duplicate stop and the meeting point appears once on its separate line

#### Scenario: Same-tour departures
- **WHEN** same-agency offers of one tour differ only by date
- **THEN** one card shows the count of other dates while detail preserves their choice

#### Scenario: Grouped hotel package
- **WHEN** compatible package products in one agency family own several dates, hotels and room-rate offers for the same route and stay
- **THEN** search shows one compact family card and detail presents date-first dependent hotel/rate choices without merging their prices, dates or room facts

#### Scenario: Date narrows hotel choices
- **WHEN** one family has hotel A on dates 1 and 2 and hotel B only on date 2
- **THEN** selecting date 1 shows only hotel A, while selecting date 2 shows both hotels with each date-owned price

#### Scenario: Compact family card
- **WHEN** a family has dozens of hotels and departures
- **THEN** its card shows bounded counts and a representative or from-price without listing every option or expanding the card height unboundedly

#### Scenario: Repeated equivalent search rows
- **WHEN** one agency and tour produce repeated rows with the same displayed facts and date
- **THEN** they form one card without a false extra-date count, while distinct origin, price or hotel facts remain separate

#### Scenario: Partial multi-currency base
- **WHEN** an offer supplies two valid sourced base components in different currencies and a `from` price kind
- **THEN** the card, detail summary and choice show both formatted amounts in deterministic IRR-before-USD order with a partial-price label, without FX conversion or a payable-total claim

#### Scenario: Distinct source rate choices
- **WHEN** two choices share a departure but the source labels one adult double and the other adult single
- **THEN** both choices remain visible with those source-owned labels even if one price is not a comparable search base

#### Scenario: Separate mandatory extra
- **WHEN** the offer supplies a known mandatory visa charge outside its base components
- **THEN** the card and detail label that charge separately and preserve the need for agency confirmation

#### Scenario: No usable price amount
- **WHEN** a quote-required or malformed price has no displayable original amount or components
- **THEN** the UI requests inquiry and omits empty separators and fabricated numbers

#### Scenario: Wrapped price summary
- **WHEN** a detail price amount wraps below its kind label
- **THEN** spacing separates the label and amount without rendering a literal middle-dot at the end of either line

#### Scenario: Selected accommodation group
- **WHEN** a detail has two accommodation offers with different hotel and room-rate groups
- **THEN** changing the selected offer updates the displayed named hotels, evidenced cities/nights and room-category prices without showing the other group's hotels or assigning its prices

#### Scenario: Separate cost meaning
- **WHEN** a selected offer excludes airfare or a visa charge from its published room rate
- **THEN** the detail labels those amounts separately with their source currency and approximate or exact status, without showing a fabricated payable total

#### Scenario: Unavailable room category
- **WHEN** a selected offer has a source-owned room category explicitly unavailable for registration
- **THEN** the detail shows that category with its unavailable text instead of hiding it or displaying a zero price

#### Scenario: Registration capacity on a card
- **WHEN** an offer's registration-channel booking line already says capacity needs confirmation
- **THEN** the card shows that message once and does not repeat it in the availability badge

#### Scenario: Repeated consecutive stop
- **WHEN** consecutive source stops have the same display name
- **THEN** the compact route shows that name once and the expanded stop list retains both source stops in order

#### Scenario: Result agency count
- **WHEN** three enabled agencies are in meta but only one has results under active filters
- **THEN** the result summary counts one agency

#### Scenario: Text-search match badge
- **WHEN** a text query matches a tour title
- **THEN** the card shows a Persian search-match label without exposing the internal `query` key

#### Scenario: Source price field label
- **WHEN** detail renders a normalized rate originating from a source field such as `personPrice`
- **THEN** it shows a Persian semantic label and never exposes the raw field name

#### Scenario: Canonical place presentation
- **WHEN** an offer retains a source destination label with a parenthetical country suffix
- **THEN** its title and route show the canonical place name without the suffix while provenance retains the original label

#### Scenario: Long dated package choice list
- **WHEN** a grouped route + hotel + stay product owns more date choices than fit comfortably in the detail view
- **THEN** choices are ordered by nearest departure, the initial set stays compact, and an accessible control reveals the remaining dates without discarding them

#### Scenario: Changeable momentary price
- **WHEN** an offer's source marks its observed package price as not guaranteed
- **THEN** cards and details describe it as indicative/changeable rather than a firm per-person price

### Requirement: Authenticated real-v2 preview integration
The isolated preview SHALL use the committed v2 meta, places, search, detail and options HTTP responses for normal viewing, with sanitized mocks reserved for tests and failure demonstrations. It SHALL preserve opaque cursors and respond to catalog-version 409 by restarting search. Its local runner SHALL use only loopback, a disposable synthetic session, and read-only catalog access without changing production authentication. It SHALL NOT invoke the legacy quote route or any agency endpoint.

#### Scenario: Partial or unknown real facts
- **WHEN** a current offer has unknown origin, unresolved stops or no comparable per-person IRR amount
- **THEN** the preview displays only its evidenced cached values, explains active unknown matches, and leaves noncomparable prices unconverted

#### Scenario: Formerly quote-capable offer
- **WHEN** a selected offer advertises a legacy `capabilities.live_quote` value
- **THEN** the Mini App ignores that interactive capability and shows cached facts, observation time and source confirmation

#### Scenario: Feature flag disabled
- **WHEN** `/api/me.features.tours_v2_enabled` is false or absent
- **THEN** the existing v1 Tahagasht Tours UI remains the default and the unified UI does not initialize

#### Scenario: Feature flag enabled
- **WHEN** the authenticated bootstrap reports `tours_v2_enabled=true`
- **THEN** the unified multi-agency Tours UI initializes and uses v2 cached search/detail/options without the v1 controller also binding to the tab

### Requirement: Round-two controls
The preview SHALL render fewer than eight detail offer choices as RTL-safe radio cards, render facet selections as pill buttons with `aria-pressed` and no visible checkbox squares, keep the collapsed development panel clear of card content, and keep the calendar's final week above its footer.

#### Scenario: Multiple offer prices
- **WHEN** a detail has several offers with long prices
- **THEN** the full date, price kind and amount remain readable in each selectable card

### Requirement: Agency-neutral unified Tours presentation
The unified v2 Tours UI SHALL use agency IDs only as data keys and SHALL obtain displayed agency names from meta `agencies[].name_fa`. Preview failure demonstrations SHALL select their affected agency from preview fixture data. Runtime Tours JavaScript SHALL contain no registered agency slug or Persian agency name.

#### Scenario: Agency label from meta
- **WHEN** a result or warning identifies an agency whose meta row has `name_fa`
- **THEN** the card, detail, filter and warning display that Persian meta name without a hard-coded or result-payload agency name

#### Scenario: Missing agency metadata
- **WHEN** a result or warning references an agency absent from loaded meta
- **THEN** the UI displays a neutral agency label rather than an ID or an unverified alternate name

#### Scenario: Preview agency failure
- **WHEN** a preview fixture marks any agency unavailable or stale
- **THEN** only the fixture-selected agency is filtered or marked stale, and the warning uses its meta name

### Requirement: Unified quote form uses a bounded Jalali travel range
The unified Tours quote form SHALL collect departure and return through one Jalali range picker, display Persian digits, and submit ISO `start_date` and `end_date` in the existing quote request structure. The picker SHALL enforce the selected offer's `quote_inputs.constraints` for the departure horizon and minimum and maximum nights. Traveler-number fields SHALL display Persian digits while accepting Persian, Arabic, and Latin digit entry.

#### Scenario: Valid quote range
- **WHEN** a user selects departure and return dates allowed by the selected offer and submits a valid party
- **THEN** the form displays the Jalali range and sends the corresponding ISO dates and unchanged party structure to the quote endpoint

#### Scenario: Invalid quote range
- **WHEN** a user tries to select a past or out-of-horizon departure, or a return outside the allowed night range
- **THEN** the picker prevents application of that range and does not submit a quote request

#### Scenario: Flexible numeric entry
- **WHEN** a user enters traveler counts using Latin, Arabic, or Persian digits
- **THEN** the form displays Persian digits and submits the same numeric counts after validation

### Requirement: Unified tab source badge matches the active section
The unified Tours tab SHALL hide the Map source badge while Tours is active and SHALL restore the badge when the Map tab is active. The legacy Tours controller SHALL retain its existing behavior.

#### Scenario: Switching between unified Tours and Map
- **WHEN** a user opens the unified Tours tab and then returns to Map
- **THEN** the Map source badge is absent on Tours and visible again on Map

### Requirement: First-paint Mini App boot feedback
The Mini App SHALL paint boot feedback without waiting for the Telegram SDK. While Tours is preparing, its tab SHALL retain the label «تورهای سفر», show a busy indicator with `aria-busy` and `aria-disabled`, and remain tappable to open a Tours placeholder with a search-header skeleton, three card skeletons and a polite «در حال آماده‌سازی تورها…» status. Pending Map content SHALL show a light skeleton and «در حال بارگذاری…». Feedback SHALL use semantic theme tokens and respect reduced motion.

#### Scenario: Slow SDK or authentication
- **WHEN** the SDK or authentication is still pending after the initial document paints
- **THEN** visible boot feedback is present and tapping Tours opens its loading panel without requiring authenticated data

### Requirement: Bounded honest boot progress and retry
Boot feedback SHALL report connection, login and Tours-loading stages without fake percentages. Pending boot SHALL add a slow-connection message after 12 seconds and stop its spinner with an error/retry control after 30 seconds or an error. Retry SHALL rerun unfinished boot/gate work on the page, avoid duplicate controllers, and ignore abandoned attempts. A reload SHALL be permitted only when the deferred SDK has prevented app execution.

#### Scenario: Slow connection
- **WHEN** Tours readiness remains pending for 12 seconds
- **THEN** the UI adds «اتصال کند است؛ هنوز در حال تلاش…» while continuing the current attempt

#### Scenario: Timeout and retry
- **WHEN** boot reaches 30 seconds without readiness or fails and the user chooses «تلاش دوباره»
- **THEN** the spinner has stopped, the failure is explained, and a fresh bounded attempt can settle without stale responses overriding it

### Requirement: Independent Tours readiness work
The authenticated ready event SHALL be dispatched immediately after `/api/me` succeeds without awaiting Maps job restoration. V2 asset downloads SHALL overlap while preserving script dependency execution order, and authenticated Tours metadata SHALL be fetched alongside asset loading. Tours SHALL become usable when its metadata is ready without waiting for first search results. Guest, flag-off v1, quotas and private data boundaries SHALL remain intact. The client SHALL expose local performance marks for boot/authentication, assets, metadata, tab usability and first results without telemetry requests.

#### Scenario: Large last Maps job
- **WHEN** an authenticated user has a last Maps job that is slow to restore
- **THEN** Tours initialization proceeds independently and Maps restoration retains its existing ownership guards

#### Scenario: First search still loading
- **WHEN** v2 metadata succeeds while the first search is pending
- **THEN** the Tours controls are usable and result loading remains visible

#### Scenario: Flag off or guest
- **WHEN** v2 is disabled or the user is unauthenticated
- **THEN** the existing v1 or guest view settles without an indefinite boot spinner or unauthorized data access

### Requirement: Preserve Telegram launch parameters before SDK initialization
Application scripts MUST preserve the opaque Telegram launch fragment without rewriting `location.hash` or replacing its history entry before the Telegram SDK has read its launch parameters. Early boot rendering and interaction SHALL remain usable without consuming, logging or exposing those parameters. Normal Map/Tours filter hashes SHALL continue to work after SDK initialization.

#### Scenario: Initial boot precedes the deferred SDK
- **WHEN** the boot shell renders before the SDK with `tgWebAppData` and other Telegram launch parameters in the fragment
- **THEN** it SHALL retain the fragment exactly and perform no history replacement that removes launch parameters

#### Scenario: Pending boot interaction and retry
- **WHEN** the user switches pending tabs, boot stages change, or timeout and retry occur while Telegram launch parameters remain in the fragment
- **THEN** the shell SHALL update its UI without rewriting that fragment

#### Scenario: Signed fresh launch authenticates the unified UI
- **WHEN** an authorized deploy verification opens the deployed app with a valid signed Telegram launch fragment in a fresh owned browser context and unified Tours is enabled
- **THEN** the real SDK SHALL supply nonempty initData, normal session login SHALL succeed, the guest state SHALL be hidden and unified Tours SHALL render current results
- **AND** verification SHALL not pre-seed authentication, replace the SDK, expose signed parameters or touch operator-owned tabs

#### Scenario: Normal navigation retains filter state
- **WHEN** Map/Tours navigation uses an ordinary application fragment after SDK initialization
- **THEN** the existing tab and shared Tours filter-hash behavior SHALL remain unchanged

### Requirement: Progressive product option cards
Unified v2 search SHALL present one card per agency-owned sellable product identity after evaluating every active filter against one coherent offer. A reviewed dynamic package family MAY supply a shared card identity only for one exact route and stay length; otherwise the normalized product identity SHALL be used. Card summaries SHALL report matching offer count, current departure count/range, accommodation count/star range and the minimum comparable price owned by a matching offer. Detail SHALL progressively expose source-owned departure, accommodation, transport and price relationships without listing the full matrix on the card or combining values from different offers.

#### Scenario: Dynamic package card
- **WHEN** one agency publishes many four-night offers for the same exact origin and destination across dates, hotels and rooms
- **THEN** search returns one compact four-night card whose counts and minimum price are derived from matching owned offers, while a seven-night family remains a separate card

#### Scenario: Fixed product choices
- **WHEN** a fixed tour product has several departures, accommodation choices or room rates
- **THEN** it retains its product card and exposes those owned choices through the same option component

#### Scenario: Active filters constrain summary
- **WHEN** date, star, price or origin filters match only a subset of a card's offers
- **THEN** its minimum price and matched-option count are computed from that subset without borrowing another offer's facts

#### Scenario: Single choice degrades to facts
- **WHEN** a product has one eligible offer or an axis has one value
- **THEN** detail shows the value as a fact and does not require a redundant selector

### Requirement: Bounded authenticated option exploration
The v2 API SHALL provide an authenticated, CSRF-protected product-options operation that accepts inherited search filters, a date-first or hotel-first direction, exact selected axis values, deterministic sort and a bounded cursor. It SHALL return contextual axis values with counts and minimum comparable prices plus a page of coherent offer summaries. Page size SHALL be at most 20, response payload SHALL be bounded, and cursors SHALL be request- and catalog-version-bound. The response SHALL preserve original price currencies/components, price kind/basis, availability, observation time and public source link without raw source data.

#### Scenario: Date selects hotels
- **WHEN** a user selects a departure date
- **THEN** the accommodation page contains only hotels, rooms and boards owned by current offers applicable to that date

#### Scenario: Hotel selects dates
- **WHEN** a user switches to hotel-first and selects an accommodation
- **THEN** the date axis contains only dates with current offers for that accommodation and their owned minimum prices

#### Scenario: Lazy accommodation page
- **WHEN** a date has more than 20 compatible accommodations
- **THEN** the first response contains at most 20 rows and a deterministic next cursor for the remaining rows

#### Scenario: Catalog changes during option paging
- **WHEN** an option cursor is reused after the catalog version changes
- **THEN** the API returns the existing catalog-changed response instead of mixing snapshots

#### Scenario: Mixed currencies remain separate
- **WHEN** one selected offer has IRR and USD components
- **THEN** the option and final summary preserve both components and do not convert or sum them

### Requirement: Accessible bidirectional option browser
The shared RTL Mini App SHALL render a scrollable Jalali date strip, a lazy accommodation list and an exact selected-offer summary using existing semantic tokens and Persian display digits. Users SHALL be able to start with a date or accommodation, sort/filter accommodations, and open the public source through a sticky summary bar. Selection SHALL survive detail navigation in the URL hash. Changing an axis SHALL retain the dependent selection only if the API confirms compatibility, otherwise clear it and announce the reason. Loading, empty and retry states SHALL be explicit, and touch targets SHALL be at least 44 px.

#### Scenario: Date-first interaction
- **WHEN** a date chip is chosen on a multi-date product
- **THEN** the hotel list loads for that date and the chosen offer summary updates without horizontal page overflow

#### Scenario: Hotel-first interaction
- **WHEN** the user chooses «اول هتل را انتخاب کنید» and selects a hotel
- **THEN** only compatible dates and their prices are shown using the same relationship data

#### Scenario: Dependent choice disappears
- **WHEN** the selected hotel has no offer on a newly selected date
- **THEN** the hotel selection clears and the interface states that another hotel must be chosen

#### Scenario: Empty date
- **WHEN** no current accommodation remains for a selected date
- **THEN** the interface says «برای این تاریخ هتلی موجود نیست — تاریخ دیگری انتخاب کنید»

#### Scenario: Share and back restoration
- **WHEN** a product, date and hotel selection is encoded in the hash and the detail is reopened or restored
- **THEN** the UI requests and restores only valid current selections and preserves the result-list scroll position

### Requirement: Source-owned traveler party calculator
After a departure is selected, the shared option detail SHALL show exactly the traveler price rows owned by current offers for that departure and selected accommodation. Each row SHALL retain its source label, traveler category, age range, bed and occupancy facts and known per-person currency components. The client SHALL calculate each currency total as the sum of selected count multiplied by its owned unit component, without conversion or a source request. It SHALL require at least one adult, enforce coherent known date capacity, show the price kind and observation time, and offer an expandable per-type calculation breakdown.

#### Scenario: Mixed-currency party total
- **WHEN** selected traveler rows contain IRR and USD unit components
- **THEN** the live total shows summed toman and dollar parts separately in a stable order and never reads a currency-rate endpoint

#### Scenario: Source traveler semantics
- **WHEN** child, infant, twin-room and single-room rows publish age, bed or occupancy facts
- **THEN** the steppers show those source-owned labels and facts without merging distinct traveler rows

#### Scenario: Adult and capacity validation
- **WHEN** the party has no adult or its total count would exceed a coherent known date capacity
- **THEN** the calculator marks the party invalid and prevents that increment from becoming the displayed valid total

#### Scenario: Fixed-party package price
- **WHEN** a source price line is explicitly tied to a fixed two-adult search and has no independently priced traveler rows
- **THEN** the calculator is disabled and explains that another party composition must be confirmed on the agency site

#### Scenario: No interaction-time source request
- **WHEN** a traveler count changes
- **THEN** the total is recomputed from the authenticated catalog response without calling the source website or any currency-rate endpoint

### Requirement: Cached-only Mini App tour interactions
Every Maps/Tours Mini App interaction SHALL use only facts already written by the periodic crawler to the normalized catalog and versioned projection. The Mini App SHALL NOT initiate an agency website/API, browser, currency-rate or live-quote request when a user opens detail or changes a departure, hotel, room, transport or traveler count. Detail SHALL show the cached observation time and a public source link for confirmation. Missing cached facts SHALL remain unknown or unsupported until a later scheduled refresh.

#### Scenario: Cached option interaction
- **WHEN** a user changes any option or passenger count
- **THEN** only first-party catalog/search/detail/options requests and local arithmetic occur, with no agency request

#### Scenario: Confirm at source
- **WHEN** cached price or capacity can change after its observation time
- **THEN** detail shows when it was observed and provides the public agency link for confirmation

#### Scenario: Missing cached combination
- **WHEN** the periodic crawler has not captured a requested combination
- **THEN** the Mini App reports it as unavailable or unknown and does not attempt a live source lookup


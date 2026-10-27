## ADDED Requirements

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

## MODIFIED Requirements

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

## ADDED Requirements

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
Offer cards SHALL identify agency, trip kind, ordered route or meeting point, date kind, duration, transport, price kind/basis, availability, match/unknown reasons and freshness. Details SHALL preserve applicable offer choices, itinerary, hotels and services when supplied, and SHALL expose live quotation only for supported offers.

#### Scenario: Relaxed match with unknown stars
- **WHEN** a relaxed result has unknown stars
- **THEN** its card explains that the agency did not publish that filter fact

#### Scenario: Long route
- **WHEN** a route has more than the compact card can show
- **THEN** the complete evidenced source order remains available through an expansion control

#### Scenario: Generic or missing image
- **WHEN** an offer image is missing or explicitly marked generic
- **THEN** the card omits the image region; otherwise a lazy-loaded 16:9 thumbnail no taller than 140 px is shown

#### Scenario: Tahagasht promotional image
- **WHEN** a Tahagasht offer carries its repeated promotional image
- **THEN** the preview card omits that image entirely without leaving an empty region

#### Scenario: Indistinguishable detail choices
- **WHEN** multiple offers of a tour have the same displayed distinguishing facts
- **THEN** the detail shows one choice and explains that the similar options need inquiry, while distinct offers remain separately selectable

#### Scenario: Immediate quote wording
- **WHEN** a detail presents quote support or its unavailable state
- **THEN** its Persian wording uses «استعلام آنی»

#### Scenario: Readable quote expiry
- **WHEN** a quote returns an offset-bearing expiry instant
- **THEN** the preview states its validity through a Jalali date and 24-hour time labelled Tehran, without showing raw ISO text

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
The preview SHALL render only evidenced route nodes, compact unknown facts, meaningful duration and availability labels, and one card for otherwise identical same-tour offers differing only by date. It SHALL retain all offers in the detail picker and shall not merge across agencies or merge offers with different origin, price or hotel.

#### Scenario: Unknown origin with meeting point
- **WHEN** an offer has no origin city and its only stop equals its meeting point
- **THEN** the route omits that duplicate stop and the meeting point appears once on its separate line

#### Scenario: Same-tour departures
- **WHEN** same-agency offers of one tour differ only by date
- **THEN** one card shows the count of other dates while detail preserves their choice

#### Scenario: Repeated equivalent search rows
- **WHEN** one agency and tour produce repeated rows with the same displayed facts and date
- **THEN** they form one card without a false extra-date count, while distinct origin, price or hotel facts remain separate

### Requirement: Authenticated real-v2 preview integration
The isolated preview SHALL use the committed v2 meta, places, search and detail HTTP responses for normal viewing, with sanitized mocks reserved for tests and failure demonstrations. It SHALL preserve opaque cursors and respond to catalog-version 409 by restarting search. Its local runner SHALL use only loopback, a disposable synthetic session, and read-only catalog access without changing production authentication.

#### Scenario: Partial or unknown real facts
- **WHEN** a current offer has unknown origin, unresolved stops or no comparable per-person IRR amount
- **THEN** the preview displays only its evidenced values, explains active unknown matches, and leaves noncomparable prices unconverted

#### Scenario: Quote-capable offer
- **WHEN** a selected offer advertises `capabilities.live_quote`
- **THEN** the detail exposes the existing authenticated Tahagasht quote workflow for that offer only

#### Scenario: Feature flag disabled
- **WHEN** `/api/me.features.tours_v2_enabled` is false or absent
- **THEN** the existing v1 Tahagasht Tours UI remains the default and the unified UI does not initialize

#### Scenario: Feature flag enabled
- **WHEN** the authenticated bootstrap reports `tours_v2_enabled=true`
- **THEN** the unified multi-agency Tours UI initializes and uses v2 search without the v1 controller also binding to the tab

### Requirement: Round-two controls
The preview SHALL render fewer than eight detail offer choices as RTL-safe radio cards, render facet selections as pill buttons with `aria-pressed` and no visible checkbox squares, keep the collapsed development panel clear of card content, and keep the calendar's final week above its footer.

#### Scenario: Multiple offer prices
- **WHEN** a detail has several offers with long prices
- **THEN** the full date, price kind and amount remain readable in each selectable card

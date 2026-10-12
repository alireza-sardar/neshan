## MODIFIED Requirements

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

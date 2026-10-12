## ADDED Requirements

### Requirement: Unified offer search preview
The isolated Tours preview SHALL display Tahagasht and Dalahoo offers in one search surface, with agency as a multi-select filter. It SHALL use v2-shaped meta, places, search and detail responses through a swappable mock/real adapter and SHALL preserve the existing Maps shell.

#### Scenario: Agency selection
- **WHEN** a user selects either agency or both
- **THEN** one results list displays matching offer-level cards with agency labels, without agency tabs

#### Scenario: Unknown source fact
- **WHEN** an offer lacks an evidenced origin city, date, hotel or comparable price
- **THEN** the preview displays the supplied fact or an explicit unknown/quote label without inventing a city, date, hotel or converted price

### Requirement: Accessible filter workflow
The preview SHALL provide destination autocomplete, origin and date controls, quick trip-kind/agency chips, contextual advanced facets, active-filter removal, strict/relaxed matching, sort and sharable filter state. Inputs and controls SHALL have accessible labels, keyboard focus and mobile touch targets.

#### Scenario: Contextual option with zero count
- **WHEN** a facet option has zero matching offers
- **THEN** it remains visible, disabled, with its count and an explanation

#### Scenario: Restored search
- **WHEN** the preview is reopened from its filter-state URL hash
- **THEN** the controls and search restore those filters without including private data

### Requirement: Explainable offer cards and details
Offer cards SHALL identify agency, trip kind, ordered route or meeting point, date kind, duration, transport, price kind/basis, availability, match/unknown reasons and freshness. Details SHALL preserve applicable offer choices, itinerary, hotels and services when supplied, and SHALL expose live quotation only for supported offers.

#### Scenario: Relaxed match with unknown stars
- **WHEN** a relaxed result has unknown stars
- **THEN** its card explains that the agency did not publish that filter fact

#### Scenario: Long route
- **WHEN** a route has more than the compact card can show
- **THEN** the complete evidenced source order remains available through an expansion control

### Requirement: Recoverable unified search states
The preview SHALL show delayed-load skeletons, empty-result filter removal, dismissible agency warnings, network retry, catalog-version refresh and cursor pagination. Closing details or using Telegram BackButton SHALL preserve scroll and filter state.

#### Scenario: Catalog version changes during pagination
- **WHEN** a cursor request receives 409
- **THEN** the user sees a refreshed-results message and can restart the search without mixing pages

#### Scenario: Partial agency failure
- **WHEN** one agency is unavailable or stale but another returns offers
- **THEN** available offers remain visible with a named dismissible warning

### Requirement: Reviewable compact mobile search and calendar
The preview SHALL keep search controls reachable without obscuring results, show a compact search summary while scrolling, and collect dates in a Saturday-first Jalali range picker while sending ISO dates to the API. Its theme SHALL follow Telegram's explicit scheme first and the device preference otherwise.

#### Scenario: Mobile scroll
- **WHEN** results are scrolled on a narrow screen
- **THEN** only a summary bar no taller than 56 px and quick chips may remain sticky, without covering cards

#### Scenario: Date selection
- **WHEN** the user picks a Jalali range or quick date chip
- **THEN** Persian calendar dates are displayed and corresponding ISO dates are submitted

### Requirement: Concise truthful offer presentation
The preview SHALL render only evidenced route nodes, compact unknown facts, meaningful duration and availability labels, and one card for otherwise identical same-tour offers differing only by date. It SHALL retain all offers in the detail picker and shall not merge across agencies or merge offers with different origin, price or hotel.

#### Scenario: Unknown origin with meeting point
- **WHEN** an offer has no origin city and its only stop equals its meeting point
- **THEN** the route omits that duplicate stop and the meeting point appears once on its separate line

#### Scenario: Same-tour departures
- **WHEN** same-agency offers of one tour differ only by date
- **THEN** one card shows the count of other dates while detail preserves their choice

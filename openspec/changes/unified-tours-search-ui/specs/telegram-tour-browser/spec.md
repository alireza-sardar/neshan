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

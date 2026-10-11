## ADDED Requirements

### Requirement: Authenticated date-selected live quotes
The tour detail UI SHALL expose supported source online quotation through an authenticated CSRF-protected route, accepting explicit dates, origin and room travelers without consuming Maps quota. It SHALL distinguish live results from published prices and display exact flight route/timing, hotel, room, meal, monetary basis, query dates/party, freshness, partial/error state and confirmation requirements when evidenced. Current eligibility SHALL also protect direct quote requests; unsupported tours SHALL have an informative explanation.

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

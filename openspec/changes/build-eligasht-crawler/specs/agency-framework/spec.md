## ADDED Requirements

### Requirement: Bounded search-window agency collection
An agency whose source publishes date/party search windows SHALL preserve the
source-owned route, date, nights, pagination and stock dimensions. The provider
SHALL record every dropped row with a source-specific reason and SHALL not add
unobserved search filters.

#### Scenario: Finished page with positive inventory
- **WHEN** a source result page is finished and a room and all required flight legs have positive stock
- **THEN** the provider may normalize its owned route/date/room option

#### Scenario: Incomplete source window
- **WHEN** a source window is pending, empty, failed or exhausted before its published pages complete
- **THEN** it is retained with its reason and does not establish current availability

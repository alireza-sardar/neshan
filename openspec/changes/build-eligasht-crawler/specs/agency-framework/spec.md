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

### Requirement: Atomic raw generations and cached dynamic options
A search-window provider SHALL retain the active and immediately preceding
complete raw page generations. It SHALL promote a generation only after source
pagination validation. Room and flight-alternative expansion SHALL be bounded,
additive and unable to suppress a promoted base result. Interactive clients
SHALL use only normalized cached source options.

#### Scenario: Replacement capture fails
- **WHEN** a replacement search or option expansion fails after a prior page
generation was promoted
- **THEN** the prior complete base generation remains readable and published
according to its freshness policy

#### Scenario: Alternative flight is not expanded
- **WHEN** a source hotel has no cached alternative-flight price response
- **THEN** the default cached flight option remains available and the client is
told that another-flight price must be confirmed on the source

## MODIFIED Requirements

### Requirement: Exact location filters
Origin/destination filters SHALL require normalized equality against supplied city/name/code/bilingual aliases rather than partial-name or inferred country matches. Each offer SHALL match its own identified origin when supplied; only an offer without an identified origin SHALL fall back to the product origin alternatives.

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

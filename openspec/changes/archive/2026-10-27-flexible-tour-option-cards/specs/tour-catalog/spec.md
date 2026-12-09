## ADDED Requirements

### Requirement: Indexed sellable-card option relationships
The versioned search projection SHALL retain every eligible offer with its normalized product identity and optional reviewed dynamic-family identity. The effective card identity SHALL be the reviewed family for explicitly grouped dynamic packages and the normalized product for all other tours. It SHALL materialize safe departure, accommodation, transport, price, availability and observation facts sufficient to query coherent option relationships without reading every normalized bundle. A projection rebuild SHALL preserve normalized bundles, raw evidence and immutable history.

#### Scenario: Fixed product projection
- **WHEN** one normalized product owns several current offers
- **THEN** the projection retains every offer under that product's card identity and does not merge their individual relationship facts

#### Scenario: Dynamic family projection
- **WHEN** bounded products share a reviewed exact route and stay-length family identity
- **THEN** their offers share one card identity while product IDs and owned facts remain distinct

#### Scenario: Same-offer relationship query
- **WHEN** date and accommodation constraints are applied
- **THEN** each matching price, transport and availability fact comes from one offer satisfying both constraints

#### Scenario: Incompatible projection version
- **WHEN** the stored projection predates the option relationship fields
- **THEN** v2 returns the typed rebuild-needed response until an explicit offline rebuild completes

### Requirement: Projected traveler price relationships
The versioned search projection SHALL retain public normalized `PriceLine` relationship facts needed for a party total: source label, traveler category, age bounds, bed requirement, room occupancy, quantity constraints, known currency components and observation time. The options query SHALL return a bounded deduplicated set from current offers that own the selected card, departure and accommodation. It SHALL report capacity only when the applicable offers agree and SHALL never derive a traveler rate from a fixed-party package amount.

#### Scenario: One row per traveler type
- **WHEN** a departure publishes adult twin, adult single, child with-bed, child without-bed and infant rows
- **THEN** the option response preserves all five distinct rows and their currency components

#### Scenario: Conflicting capacity
- **WHEN** applicable offer rows disagree on departure capacity
- **THEN** the party response reports capacity as unknown instead of choosing a bound

#### Scenario: Fixed search constraint
- **WHEN** a normalized line records a fixed traveler count in its quantity constraints
- **THEN** the projection exposes the constraint so the generic client disables extrapolation

### Requirement: Periodic cached interaction facts
The periodic agency refresh SHALL collect and normalize every source fact exposed through interactive tour selection, including departures, accommodation and room choices, transport facts, traveler price rows, capacity, availability and observation time. Search, detail and option projection readers SHALL operate only on the local catalog and projection and SHALL NOT invoke an agency provider, browser, source API, currency service or live-quote engine. Missing relationships SHALL remain unknown until a later refresh.

#### Scenario: Option selection uses the catalog
- **WHEN** a user changes a date, hotel, room, transport or traveler count
- **THEN** the response and calculation use only saved owned facts and initiate no source request

#### Scenario: Cached fact is unavailable
- **WHEN** the latest periodic refresh did not capture a requested relationship
- **THEN** the app reports it as unknown or unsupported and links to the public source instead of fetching it interactively

### Requirement: Large-catalog card and option projection
The catalog SHALL materialize versioned per-card aggregates and indexed offer/departure/accommodation relationships during offline projection so interactive search and option paging remain bounded as enabled agencies exceed 100,000 offers.

#### Scenario: Hundred-thousand-offer interaction budget
- **GIVEN** a representative projection with at least 100,000 current offers and a card with at least 36,000 option rows
- **WHEN** representative card searches and 20-row option pages are measured locally against the saved catalog
- **THEN** each search SHALL complete in under 1 second
- **AND** each option page SHALL complete in under 300 milliseconds
- **AND** the measurement SHALL report row counts, workload, response bytes, CPU, wall time and peak RSS

#### Scenario: Atomic aggregate publication
- **WHEN** the offline projection rebuild completes after the periodic agency refresh
- **THEN** its evidence rows, card aggregates and indexed option relationships SHALL become readable together
- **AND** an incremental product save SHALL mark materialized aggregates dirty
- **AND** while dirty, readers SHALL use authoritative offer rows instead of partially updated summaries
- **AND** a reader SHALL reject an incompatible projection rather than serve mismatched facts

#### Scenario: Relationship fidelity survives materialization
- **WHEN** a card contains multiple dates, accommodations, rooms, flights or price rows
- **THEN** every option relationship SHALL remain traceable to one complete normalized offer and its owned departure
- **AND** precomputation SHALL NOT combine facts from different offers or stay lengths

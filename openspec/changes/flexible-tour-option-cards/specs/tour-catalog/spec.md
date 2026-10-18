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

## MODIFIED Requirements

### Requirement: Provider contract validation
Every new agency crawler SHALL inherit `BaseTravelCrawler`, implement its required `agency`, `capabilities`, `discover_tours`, `collect_tour` and `normalize_tour` components, and register its provider through the shared agency registry. Registered providers SHALL supply stable agency/capability identity, discovery, collection and validated normalization, rejecting another agency's references or bundles. Source-specific variations SHALL remain behind this shared contract and use the base crawl orchestration, validation, events and normalization checkpoints.

#### Scenario: Incomplete provider
- **WHEN** a subclass lacks a required abstract method
- **THEN** it cannot be instantiated

#### Scenario: Cross-agency output
- **WHEN** a provider emits a tour for a different agency
- **THEN** validation rejects it

#### Scenario: New agency with different source structure
- **WHEN** a new agency uses different DOM markup or API response fields
- **THEN** its provider implements the shared ABC and maps evidenced source observations to validated shared bundles without replacing the consumer-facing contract

#### Scenario: Provider bypasses the shared ABC
- **WHEN** a registered crawler factory returns an implementation that does not inherit `BaseTravelCrawler`
- **THEN** the shared registry rejects the implementation

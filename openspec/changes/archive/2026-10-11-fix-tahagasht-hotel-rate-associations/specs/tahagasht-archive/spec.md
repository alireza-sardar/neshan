## ADDED Requirements

### Requirement: Detail hotel price-card provenance
Tahagasht detail extraction SHALL retain each published hotel-price card's boundary, ordered hotel members and matching price-row context across Python/offline and browser compatibility paths. Individual member facts SHALL come from their source hotel blocks; displayed amounts and currency evidence SHALL not be replaced by hidden sorting/filter values.

#### Scenario: Combination with five traveler rows
- **WHEN** a price card has two hotel blocks and five traveler price rows
- **THEN** both hotel blocks and all five price rows retain the same card identity and their own source facts

#### Scenario: Mixed price components
- **WHEN** a card publishes more than one currency component
- **THEN** all components preserve the same evidenced accommodation-card context and original units

#### Scenario: Offline extraction upgrade
- **WHEN** the extraction version changes without new source bytes
- **THEN** the archived page can be re-extracted offline while its immutable source history remains

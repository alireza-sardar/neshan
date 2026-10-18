## ADDED Requirements

### Requirement: Search-window price provenance
Catalog offers sourced from a dynamic search SHALL retain the source price basis,
guarantee state and observation time. A source-marked non-guaranteed price SHALL
remain non-guaranteed and SHALL not be converted or merged with another currency.

#### Scenario: Time-sensitive room rate
- **WHEN** the source marks a room price as changeable or non-guaranteed
- **THEN** the normalized offer identifies it as time-sensitive with its observation time

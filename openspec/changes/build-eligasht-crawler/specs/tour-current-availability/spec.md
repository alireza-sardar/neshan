## ADDED Requirements

### Requirement: Flight-and-room stock qualification
For an agency package that combines flight and hotel inventory, current eligibility SHALL require positive source stock for the selected room and all required selected flight legs, in addition to fresh completed source results.

#### Scenario: Hotel stock without a return seat
- **WHEN** a result has a positive room count but a selected return flight has no positive seat count
- **THEN** that result is retained as rejected and is not published as current

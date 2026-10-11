## MODIFIED Requirements

### Requirement: Explained hotel rate choices
Each price choice SHALL identify its evidenced hotel/stays and available meal/night context, explain known traveler/room/bed/age and charge-basis facts, and retain original row text access. Unbound advertisements SHALL explicitly state that a hotel/room is not specified. Missing facts SHALL not be guessed; explicitly unpriced meaningful source rows SHALL request confirmation instead of presenting a numeric amount.

#### Scenario: Different hotels and room rates
- **WHEN** hotels A and B each publish double/single-room or child rates
- **THEN** their tables appear under their own hotel headings, with per-person/per-room basis distinguished and no cross-hotel association

#### Scenario: Unbound starting price
- **WHEN** a category advertisement has no accommodation association
- **THEN** it is labelled as an advertised rate without a specified hotel/room, not as another hotel package

#### Scenario: Unknown or partially priced row
- **WHEN** a meaningful source row is explicitly unpriced or has partial/mixed components
- **THEN** its uncertainty is stated without a fabricated total and original rate text remains accessible

#### Scenario: Multi-city accommodation choice
- **WHEN** a rate belongs to an evidenced hotel combination across several cities
- **THEN** its table identifies every hotel in source order with arrows and each supplied city, stars and meal/night context

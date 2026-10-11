## ADDED Requirements

### Requirement: Semantic card price units
Listing price observations SHALL retain original labels/display/amount text and capture explicitly published currency units, including the recognized toman icon, with unit evidence. Missing or conflicting units SHALL remain unknown.

#### Scenario: Toman icon with starting price
- **WHEN** a category price shows a numeric amount, `شروع قیمت از` and `icon-toman`
- **THEN** its amount and label remain unchanged and the observation includes toman and icon evidence

#### Scenario: Missing or conflicting unit
- **WHEN** no recognized unit exists or published unit text conflicts with an icon
- **THEN** no single currency unit is invented

## ADDED Requirements

### Requirement: Mixed-direction tour text fidelity
Tour descriptions, ordered/unordered list items and structured facts SHALL retain original logical text and source order while isolating Latin phrases and numeric expressions in the RTL interface. List markers SHALL align on the RTL side and text SHALL wrap without horizontal overflow or treating source text as HTML.

#### Scenario: Hotel introduction with rates
- **WHEN** a description combines a Latin hotel name or meal code with Persian words, dates and slash/comma-separated numbers
- **THEN** Latin phrases and numeric expressions retain their internal order within correctly aligned RTL text

#### Scenario: Mixed list items and literal markup
- **WHEN** an ordered or unordered item mixes Persian, English, numbers and HTML-like source text
- **THEN** the item order and literal text remain intact, markers appear on the RTL side and no source markup executes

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

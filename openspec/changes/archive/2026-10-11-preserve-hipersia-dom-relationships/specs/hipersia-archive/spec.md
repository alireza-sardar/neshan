## MODIFIED Requirements

### Requirement: Hipersia source-fidelity normalization
Normalization SHALL retain separate mixed-currency amounts, original units, unknown prices and unlabeled rate alternatives; preserve explicit dates without supplying missing years; preserve ordered published programs and explicitly evidenced stays, origins, accommodation, services and policies with field provenance and unmapped public text. Extraction SHALL capture meaningful source groups, member identities, parent references, cardinality, order and scoped value ownership before flattening. Normalization, persistence and exports SHALL preserve complete evidenced accommodation combinations and individual member facts, keep repeated labels in different groups distinct, and bind rates or dates only through demonstrated structural ownership or explicit references. Header/span scope SHALL determine price basis; incomplete or ambiguous associations SHALL remain explicit unknown/partial facts without borrowing neighboring or global values. Structural ordinals SHALL remain capture-scoped and DOM display order alone SHALL NOT define travel chronology.

#### Scenario: Mixed price alternatives
- **WHEN** a detail publishes two unlabeled per-person IRR-plus-dollar rows
- **THEN** each row remains a separate offer, its currency components remain separate and no traveler or room type is invented

#### Scenario: Historical and yearless schedules
- **WHEN** a listed tour publishes a past year-qualified schedule or a yearless date
- **THEN** the past date stays historical and the yearless date remains without a fabricated Gregorian year

#### Scenario: Itinerary stops
- **WHEN** daily programs explicitly identify ordered overnight locations
- **THEN** every evidenced stay remains in source order and flight layovers are not appended

#### Scenario: Listing is not inventory
- **WHEN** a product appears in a native list without qualified fresh inventory evidence
- **THEN** publication is recorded separately, capacity stays unknown and availability requires confirmation

#### Scenario: Complete source combinations
- **WHEN** separate evidenced groups repeat a hotel label with different companions and shared rates
- **THEN** each group preserves all ordered members and their individual fields with its own correctly bound rates in persisted and exported output

#### Scenario: Scoped table header and spans
- **WHEN** a rate is owned by an amount-column header, spanned cell or explicit source reference
- **THEN** the demonstrated scope is retained and unrelated headers or labels do not supply the rate's basis or association

#### Scenario: Incomplete or ambiguous ownership
- **WHEN** a member or rate cell is missing, generic or ambiguously associated
- **THEN** raw facts and uncertainty remain visible while no neighboring member, date or price is substituted

#### Scenario: Independent authored programs and conditions
- **WHEN** distinct authored groups publish different programs, dates or condition values
- **THEN** group context is preserved and the collector does not flatten them into one invented chronological itinerary or borrow another group's conditions

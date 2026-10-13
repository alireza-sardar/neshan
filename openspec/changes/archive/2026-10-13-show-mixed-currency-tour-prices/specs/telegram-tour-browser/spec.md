## MODIFIED Requirements

### Requirement: Concise truthful offer presentation
The preview SHALL render only evidenced route nodes, compact unknown facts, meaningful duration and availability labels, and one card for otherwise identical same-tour offers differing only by date. It SHALL retain all offers in the detail picker and shall not merge across agencies or merge offers with different origin, price or hotel. When an offer's partial base has no single-currency `price.original` but has sourced `price.components`, cards and details SHALL display those components in their original currencies without summing unlike currencies or calling them a payable total. Known mandatory `additional_costs` SHALL be labelled separately, and missing or malformed amounts SHALL never render as `undefined`, `null` or an invented zero.

#### Scenario: Unknown origin with meeting point
- **WHEN** an offer has no origin city and its only stop equals its meeting point
- **THEN** the route omits that duplicate stop and the meeting point appears once on its separate line

#### Scenario: Same-tour departures
- **WHEN** same-agency offers of one tour differ only by date
- **THEN** one card shows the count of other dates while detail preserves their choice

#### Scenario: Repeated equivalent search rows
- **WHEN** one agency and tour produce repeated rows with the same displayed facts and date
- **THEN** they form one card without a false extra-date count, while distinct origin, price or hotel facts remain separate

#### Scenario: Partial multi-currency base
- **WHEN** an offer supplies two valid sourced base components in different currencies and a `from` price kind
- **THEN** the card, detail summary and choice show both formatted amounts with a partial-price label, without FX conversion or a payable-total claim

#### Scenario: Separate mandatory extra
- **WHEN** the offer supplies a known mandatory visa charge outside its base components
- **THEN** the card and detail label that charge separately and preserve the need for agency confirmation

#### Scenario: No usable price amount
- **WHEN** a quote-required or malformed price has no displayable original amount or components
- **THEN** the UI requests inquiry and omits empty separators and fabricated numbers

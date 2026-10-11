## MODIFIED Requirements

### Requirement: Published accommodation combinations
Source-published hotel combinations SHALL normalize into distinct accommodation options containing every evidenced hotel stay in source order. Detail traveler rates SHALL bind to the originating source combination rather than be joined solely by hotel name. Each hotel's individual city, stars, meals and provenance SHALL remain distinct; absent facts SHALL remain unknown. A complete explicitly published fixed package hotel group SHALL also bind its package-level traveler table to one fixed accommodation option; partial membership SHALL remain unbound.

#### Scenario: Two-city hotel combination
- **WHEN** one source card publishes Royal Paradise in Phuket and Centara Pattaya in Pattaya with shared traveler rates
- **THEN** one accommodation option contains both evidenced stays and its rates reference that option

#### Scenario: Repeated hotel across alternatives
- **WHEN** two source cards share a Phuket hotel but pair it with different Pattaya hotels and rates
- **THEN** each combination and its own rates remain independently associated

#### Scenario: Missing source combination
- **WHEN** a rate lacks an unambiguous source card or legacy hotel reference
- **THEN** it remains unbound without assigning other hotels or guessing a combination

#### Scenario: Single package table with fixed hotels
- **WHEN** one package traveler table explicitly shares a complete fixed hotel section
- **THEN** one fixed accommodation option retains all source hotel members and the table references it

#### Scenario: Partial fixed membership
- **WHEN** captured fixed group membership fails its expected cardinality
- **THEN** rates remain unbound and no neighboring hotel is substituted

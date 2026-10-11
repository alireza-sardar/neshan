## ADDED Requirements

### Requirement: Published accommodation combinations
Source-published hotel combinations SHALL normalize into distinct accommodation options containing every evidenced hotel stay in source order. Detail traveler rates SHALL bind to the originating source combination rather than be joined solely by hotel name. Each hotel's individual city, stars, meals and provenance SHALL remain distinct; absent facts SHALL remain unknown.

#### Scenario: Two-city hotel combination
- **WHEN** one source card publishes Royal Paradise in Phuket and Centara Pattaya in Pattaya with shared traveler rates
- **THEN** one accommodation option contains both evidenced stays and its rates reference that option

#### Scenario: Repeated hotel across alternatives
- **WHEN** two source cards share a Phuket hotel but pair it with different Pattaya hotels and rates
- **THEN** each combination and its own rates remain independently associated

#### Scenario: Missing source combination
- **WHEN** a rate lacks an unambiguous source card or legacy hotel reference
- **THEN** it remains unbound without assigning other hotels or guessing a combination

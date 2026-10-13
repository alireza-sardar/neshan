## MODIFIED Requirements

### Requirement: DOM relationship preservation in onboarding
Agency onboarding guidance SHALL require collectors that parse source HTML or rendered DOM to map and preserve relationships evidenced by meaningful containers, rows, headers and explicit DOM references. Guidance SHALL carry group/member identity, cardinality, source order and provenance through extraction, normalization, persistence and presentation. It SHALL scope values to their evidenced owners, distinguish combinations from alternatives, retain uncertain associations as unknown and require representative relationship regression and source checks. DOM display order alone SHALL NOT establish chronological itinerary order.

#### Scenario: Shared combination rate
- **WHEN** a source card explicitly publishes one hotel combination with shared traveler rates
- **THEN** onboarding instructs the collector to preserve every member, its individual facts and the rate's reference to the whole combination

#### Scenario: Repeated names in different groups
- **WHEN** the same hotel name occurs in different source cards with different companion hotels or rates
- **THEN** guidance requires distinct source group identities and prevents page-wide positional or name-only joins from merging the choices

#### Scenario: Table scope or incomplete group
- **WHEN** a value belongs to an evidenced table header, spanned cell or referenced panel, or a required member cannot be resolved
- **THEN** guidance preserves the demonstrated scope and marks missing or ambiguous associations without assigning a neighboring or global value

#### Scenario: Source order and verification
- **WHEN** DOM extraction is accepted for a new provider
- **THEN** guidance requires checking complete memberships, ordering and associations against scoped source observations and fixtures, while treating display order as travel order only when the source establishes it

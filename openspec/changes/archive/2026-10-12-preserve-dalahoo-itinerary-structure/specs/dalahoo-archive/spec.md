## MODIFIED Requirements

### Requirement: Dalahoo source ownership and fidelity
Normalization SHALL preserve dated trip IDs, original source text/calendar/unit, meaningful section and row ownership, ordered programs and explicit stops. Daily program display text SHALL retain source-owned narrative, icon-adjacent labels and other fragments in separate ordered lines when the DOM distinguishes them; a decorative equals sign immediately following an icon SHALL remain in original evidence but SHALL NOT become narrative punctuation. Fixed hotel group rates SHALL bind every member of the same complete group, retaining individual city/nights/stars and display order separately from travel chronology. The developer LLM SHALL interpret distinct observed daily narratives into traceable day-owned routes and applicable stays; repeated executions SHALL retain their own dates, origins, fares and capacity. Unknown modes, fractional days, dates, hotel associations and excluded costs SHALL remain explicit. Unreviewed or changed narratives SHALL be labelled as pending semantic review rather than source unavailability.

#### Scenario: Foreign group and mixed fare
- **WHEN** a fixed hotel table shares traveler rates plus indicative airfare
- **THEN** the rates reference the complete accommodation group with a partial fare and original additional-cost meaning, without synthesizing a complete total

#### Scenario: Related executions and narrative extras
- **WHEN** a primary trip has related future execution rows or a restaurant credit/single supplement
- **THEN** those facts do not replace its own date, fare, route or offer ownership

#### Scenario: Partial stay membership changes
- **WHEN** one owned stay cell changes or an additional hotel/category member appears while a reviewed member remains
- **THEN** normalization does not allocate all nights to the surviving reviewed member and retains the record pending accommodation review

#### Scenario: Icon-separated day fragments
- **WHEN** a daily paragraph contains narrative followed by an icon and a source label prefixed by a decorative equals sign
- **THEN** its display description puts the narrative and label on separate ordered lines, and the original extracted text remains traceable

#### Scenario: Literal equals in prose
- **WHEN** a paragraph contains an equals sign without the observed icon separator structure
- **THEN** the literal sign and adjacent text remain in the displayed prose

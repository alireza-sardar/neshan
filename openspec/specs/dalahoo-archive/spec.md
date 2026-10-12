# dalahoo-archive Specification

## Purpose

Collect and qualify Dalahoo public fixed departures with bounded resources and source-owned relationships.
## Requirements
### Requirement: Dalahoo shared provider and resumable collection
The Dalahoo provider SHALL inherit BaseTravelCrawler and use its validated bundle orchestration and checkpoints. It SHALL collect anonymous scoped public HTTP HTML using bounded pooled requests, decoded sizes, parser complexity, pacing, runtime and persisted discovery, with separate raw archive and normalized catalog. Identity and help SHALL perform no collection; live quotes SHALL remain unsupported.

#### Scenario: Cutoff and resume
- **WHEN** a budget interrupts detail collection
- **THEN** completed raw units remain reusable and pending units are retained for a subsequent bounded run

#### Scenario: Incomplete discovery
- **WHEN** a listing fails or its expected markup is absent
- **THEN** old observations remain retained without certifying a successful empty or newly current membership

### Requirement: Dalahoo source ownership and fidelity
Normalization SHALL preserve dated trip IDs, original source text/calendar/unit, meaningful section and row ownership, ordered programs and explicit stops. Fixed hotel group rates SHALL bind every member of the same complete group, retaining individual city/nights/stars and display order separately from travel chronology. The developer LLM SHALL interpret distinct observed daily narratives into traceable day-owned routes and applicable stays; repeated executions SHALL retain their own dates, origins, fares and capacity. Unknown modes, fractional days, dates, hotel associations and excluded costs SHALL remain explicit. Unreviewed or changed narratives SHALL be labelled as pending semantic review rather than source unavailability.

#### Scenario: Foreign group and mixed fare
- **WHEN** a fixed hotel table shares traveler rates plus indicative airfare
- **THEN** the rates reference the complete accommodation group with a partial fare and original additional-cost meaning, without synthesizing a complete total

#### Scenario: Related executions and narrative extras
- **WHEN** a primary trip has related future execution rows or a restaurant credit/single supplement
- **THEN** those facts do not replace its own date, fare, route or offer ownership

#### Scenario: Partial stay membership changes
- **WHEN** one owned stay cell changes or an additional hotel/category member appears while a reviewed member remains
- **THEN** normalization does not allocate all nights to the surviving reviewed member and retains the record pending accommodation review

### Requirement: Dalahoo positive current publication
Only an individually qualified Persian fixed departure SHALL be current: fresh matching primary listing, future exact departure, enabled same-tour registration and nonclosed capacity, evidenced exact origin and complete ordered route, timing, included mode, applicable accommodation and coherent source-owned fare. Coherent published base fares with explicitly additional costs MAY qualify while retaining partial price completeness and original currency/basis; no complete total SHALL be invented. Visa/services, expired pages and ambiguous or stale checks SHALL remain noncurrent with reasons. Publication SHALL require agency confirmation and SHALL NOT assert remaining inventory.

#### Scenario: Qualified day trip
- **WHEN** a listed future day trip satisfies source-owned route, transport, fare and registration gates
- **THEN** its validated persisted offer is current with accommodation not applicable and fresh provenance

#### Scenario: Candidate fails qualification
- **WHEN** a listed candidate lacks complete route or accommodation evidence or has ambiguous price meaning
- **THEN** its useful facts remain archived and normalized without appearing in current search

#### Scenario: Overnight domestic narrative
- **WHEN** an observed daily program explicitly orders visits and the owned stay cells identify an eco-lodge or hotel with labelled nights
- **THEN** normalization preserves that itinerary and accommodation without duplicating responsive cells or rounding fractional duration

#### Scenario: Foreign published base fare
- **WHEN** a future listed departure has enabled registration, qualified route and lodging, and a labelled per-person hotel-group rate plus explicitly indicative additional airfare
- **THEN** its published offer may be current with partial pricing, the complete hotel association and no invented final total

#### Scenario: New narrative needs review
- **WHEN** the source program has not been interpreted or has materially changed
- **THEN** it remains noncurrent pending semantic review with its source facts preserved and is not reported as unavailable on the source

### Requirement: Reproducible Dalahoo evidence
Representative fixtures and a sanitized manifest SHALL identify source URL, capture timestamp/checksum and owner selectors. Acceptance SHALL compare persisted bundles with scoped independent operator CDP observations and report actual workload and resource measurements without claiming site-wide coverage.

#### Scenario: Trace a rate association
- **WHEN** a reviewer inspects a normalized hotel rate
- **THEN** the fixture and field evidence identify its originating source group and capture

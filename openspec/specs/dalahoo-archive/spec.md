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
Normalization SHALL preserve dated trip IDs, original source text/calendar/unit, meaningful section and row ownership, ordered programs and explicit stops. Fixed hotel group rates SHALL bind every member of the same complete group, retaining individual city/nights/stars and display order separately from travel chronology. Unknown modes, fractional days, dates, hotel associations and excluded costs SHALL remain explicit.

#### Scenario: Foreign group and mixed fare
- **WHEN** a fixed hotel table shares traveler rates plus indicative airfare
- **THEN** the rates reference the complete accommodation group with a partial fare and original additional-cost meaning, without synthesizing a complete total

#### Scenario: Related executions and narrative extras
- **WHEN** a primary trip has related future execution rows or a restaurant credit/single supplement
- **THEN** those facts do not replace its own date, fare, route or offer ownership

### Requirement: Dalahoo positive current publication
Only an individually qualified Persian fixed departure SHALL be current: fresh matching primary listing, future exact departure, enabled same-tour registration and nonclosed capacity, evidenced exact origin and complete ordered route, timing, included mode, applicable accommodation and coherent source-owned fare. Foreign partial fares, visa/services, expired pages and ambiguous or stale checks SHALL remain noncurrent with reasons. Publication SHALL require agency confirmation and SHALL NOT assert remaining inventory.

#### Scenario: Qualified day trip
- **WHEN** a listed future day trip satisfies source-owned route, transport, fare and registration gates
- **THEN** its validated persisted offer is current with accommodation not applicable and fresh provenance

#### Scenario: Candidate fails qualification
- **WHEN** a listed candidate lacks complete route or accommodation evidence or has partial mixed pricing
- **THEN** its useful facts remain archived and normalized without appearing in current search

### Requirement: Reproducible Dalahoo evidence
Representative fixtures and a sanitized manifest SHALL identify source URL, capture timestamp/checksum and owner selectors. Acceptance SHALL compare persisted bundles with scoped independent operator CDP observations and report actual workload and resource measurements without claiming site-wide coverage.

#### Scenario: Trace a rate association
- **WHEN** a reviewer inspects a normalized hotel rate
- **THEN** the fixture and field evidence identify its originating source group and capture

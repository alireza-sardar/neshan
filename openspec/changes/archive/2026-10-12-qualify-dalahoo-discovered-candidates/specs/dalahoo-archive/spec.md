## ADDED Requirements

### Requirement: Dalahoo discovered candidate examination and persistence
Every valid discovered trip candidate in the combined primary-listing and sitemap cohort SHALL receive a bounded resumable detail examination. The archive SHALL preserve candidate identity, source time/hash, classifier version and approval, source rejection, pending semantic review or collection failure with reasons. A budget cutoff SHALL leave unexamined work pending; failure or missing extraction rules SHALL NOT be reported as source unavailability. Fresh completed decisions SHALL be reusable; changed evidence, membership, age or normalization version SHALL require reassessment. Approved offers SHALL pass shared bundle validation and be persisted through BaseTravelCrawler into the normalized catalog with their own origin, ordered visits, timing, transport, applicable stays and coherent fare associations. Rejected/historical facts SHALL remain separately identifiable and noncurrent; source discovery counts SHALL remain distinct from examined, normalized and approved counts. Completion SHALL require reconciliation of the selected discovery cohort with decisions and persisted bundles, with failures and semantic work reported explicitly.

#### Scenario: Resume a complete discovered cohort
- **WHEN** a request or tour budget stops candidate examination partway through a combined cohort
- **THEN** subsequent bounded runs progress through remaining candidates, preserve successful captures and report examined and pending counts separately

#### Scenario: Explicit historical rejection
- **WHEN** a sitemap detail explicitly has an expired departure or closed registration
- **THEN** its dated source facts and rejection reasons are retained without publishing a current tour from sitemap indexing

#### Scenario: Narrative implementation is pending
- **WHEN** an otherwise viable future departure has an unreviewed program
- **THEN** it remains pending semantic review until the developer interprets the owned source claims and implements their mapping, rather than being classified unavailable

#### Scenario: Approved relationship persistence
- **WHEN** a candidate passes all preserved positive current-offer gates
- **THEN** the validated persisted bundle retains the exact origin, all ordered visits, execution-owned dates and fare and complete accommodation group associations

#### Scenario: Changed or failed examination
- **WHEN** membership, evidence, freshness or normalizer version changes, or an examination fails
- **THEN** the candidate requires reassessment or a reported bounded retry and cannot be counted as a fresh approved complete result

#### Scenario: Multiple labelled boarding locations
- **WHEN** the same execution explicitly lists separate Tehran and Karaj boarding locations and times
- **THEN** the normalized product retains both exact options and each offer/departure owns its own location and evidenced time without treating them as successive itinerary stops

#### Scenario: Walking or onsite urban program
- **WHEN** a reviewed source explicitly describes walking visits or an onsite venue event without included vehicle travel
- **THEN** normalization preserves the walking facts or explicitly not-applicable transport and source-owned venue without fabricating a bus or rejecting the source for lacking one

## MODIFIED Requirements

### Requirement: Dalahoo positive current publication
Only an individually qualified Persian fixed departure SHALL be current: fresh matching primary listing, future exact departure, enabled same-tour registration and nonclosed capacity, evidenced exact origin and complete ordered route, timing, applicable included mode or explicitly reviewed onsite transport nonapplicability, applicable accommodation and coherent source-owned fare. Coherent published base fares with explicitly additional costs MAY qualify while retaining partial price completeness and original currency/basis; no complete total SHALL be invented. Visa/services, expired pages and ambiguous or stale checks SHALL remain noncurrent with reasons. Publication SHALL require agency confirmation and SHALL NOT assert remaining inventory.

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

#### Scenario: Qualified onsite experience
- **WHEN** a reviewed future listed venue experience has enabled registration, exact venue/timing and a coherent base admission fee without included vehicle travel
- **THEN** it may qualify with explicit transport nonapplicability and preserved additional-cost or credit context, without fabricating a transport mode or complete price

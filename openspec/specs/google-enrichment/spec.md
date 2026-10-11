# google-enrichment Specification

## Purpose

Collect identity-associated public Google place resources with durable progress and conservative completeness.

## Requirements
### Requirement: Place identity checks
Detail collection and active-view reuse SHALL require the requested public place identity.

#### Scenario: Wrong active place
- **WHEN** the current page belongs to another CID/feature ID
- **THEN** it is not reused for the requested place

#### Scenario: Unrelated recommendations
- **WHEN** detail data includes related places
- **THEN** they remain references rather than original-query matches

### Requirement: Independent resource jobs
Full mode SHALL track details, About, Menu, photos and reviews as independently resumable jobs with separate status and stop reasons.

#### Scenario: Missing Menu
- **WHEN** a place exposes no Menu tab
- **THEN** Menu is unavailable rather than an empty complete dataset

#### Scenario: Resource budget cutoff
- **WHEN** reviews stop midway through their action budget
- **THEN** collected reviews are committed and that resource remains pending

### Requirement: Review text fidelity
Collected reviews SHALL preserve expanded original/translated text, stable review IDs and supplied public author/owner-response data without inventing exact dates from relative labels.

#### Scenario: Collapsed later render
- **WHEN** an expanded review is seen collapsed on resume
- **THEN** the full stored comment remains

#### Scenario: Relative date
- **WHEN** Google labels a review one year ago
- **THEN** the literal relative label is retained without an inferred publication timestamp

### Requirement: Photo identity and ownership
Photos SHALL deduplicate by public stable ID or URL fallback and retain supplied URL variants, media metadata and validated place ownership.

#### Scenario: Photo alias bridge
- **WHEN** a stable ID bridges two earlier URL sightings
- **THEN** one photo remains with both variants and attribution

#### Scenario: Unrelated gallery record
- **WHEN** a gallery record belongs to a different CID
- **THEN** it is rejected for the requested place

### Requirement: Collection limit semantics
Review/photo item target zero SHALL mean no item-count target while page/action limits still bound collection; retained source records SHALL not be truncated to a newly lowered target.

#### Scenario: Lower target after resume
- **WHEN** 20 stored photos precede a new target of 6
- **THEN** the 20 stored photos remain and new work respects the current target

### Requirement: Lazy rendering retries
The collector SHALL bound initial readiness scrolls and retry supported rendering gaps without clearing already collected records.

#### Scenario: Cards appear after first scroll
- **WHEN** reviews are absent until the panel scrolls
- **THEN** budgeted readiness actions can collect them

#### Scenario: Repeated empty rendering
- **WHEN** no_rendered_items is retried repeatedly
- **THEN** automatic retries are bounded to two per readiness revision, spaced at least five minutes apart and at most once per run

### Requirement: Completeness dimensions
Resource output SHALL distinguish unavailable, limited, pending and observed completion, keeping review ID coverage separate from comment text completeness.

#### Scenario: Displayed review count reached
- **WHEN** collected review IDs reach the displayed total but some comments remain collapsed
- **THEN** ID coverage can be complete while text completeness is false

#### Scenario: All bounded jobs attempted
- **WHEN** every requested resource attempt ends
- **THEN** content_complete remains false without authoritative totals for all resources

### Requirement: Public facts and hour normalization
Enrichment SHALL preserve supplied explicit negative attributes, pricing, hours and panel text while leaving ambiguous clock values unknown.

#### Scenario: Midnight display label
- **WHEN** structured hours omit a clock but a valid public display label supplies it
- **THEN** the normalized clock records display-label derivation and preserves the source observation timestamp

#### Scenario: Invalid hour
- **WHEN** a label contains 24:30 or ambiguous timing
- **THEN** it is not exported as a valid clock


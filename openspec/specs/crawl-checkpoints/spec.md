# crawl-checkpoints Specification

## Purpose

Preserve provider-scoped observations and unfinished work across budgets, errors and restarts.

## Requirements
### Requirement: Compatible checkpoint identity
Resume SHALL require a matching provider, query, geographic identity and discovery policy, while ranking changes SHALL leave crawl identity unchanged.

#### Scenario: Provider mismatch
- **WHEN** a Google run is pointed at a Neshan checkpoint even with fresh requested
- **THEN** another provider checkpoint is not cleared

#### Scenario: Language mismatch
- **WHEN** Google language or discovery paging changes
- **THEN** a distinct checkpoint is used or explicit incompatible resume is rejected

### Requirement: Durable partial work
Accepted records and pending work SHALL survive a budget cutoff or partial failure.

#### Scenario: Failed tile
- **WHEN** a tile yields records and then fails
- **THEN** its accepted data remains and unfinished work stays pending

#### Scenario: Budget resume
- **WHEN** the next invocation uses compatible settings
- **THEN** completed work stays completed and pending work resumes with deduplication

### Requirement: Atomic state transitions
Completion of a read and scheduling of its follow-up work SHALL be committed together.

#### Scenario: Interrupted transaction
- **WHEN** a failure occurs while recording a completed read and enrichment work
- **THEN** neither half is committed independently

### Requirement: Identity deduplication
Place records SHALL deduplicate by stable source identity and retain richer source fields with observation provenance.

#### Scenario: Repeated sighting
- **WHEN** the same place appears in neighboring searches
- **THEN** one location remains with accumulated sources and first/last observation times

### Requirement: Migration preservation
Supported checkpoint upgrades SHALL preserve existing locations and resume state, using a backup before the documented Neshan legacy migration.

#### Scenario: Legacy upgrade
- **WHEN** a legacy Neshan checkpoint is first opened by the newer schema
- **THEN** a pre-migration backup exists and prior locations remain

### Requirement: Depth and resource expansion
Increasing supported depth or collection limits SHALL reopen only the corresponding limited work without resetting unrelated complete work.

#### Scenario: Deeper scan
- **WHEN** max depth is increased on a saturated checkpoint
- **THEN** limited geographic cells can be revisited

#### Scenario: More photos
- **WHEN** only the photo limit is raised
- **THEN** photo work can reopen while completed details/About/Menu remain cached


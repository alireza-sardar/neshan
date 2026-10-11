# neshan-enrichment Specification

## Purpose

Collect available public Neshan facts and bounded resources with explicit source and completeness metadata.

## Requirements
### Requirement: Enrichment modes
Neshan SHALL support none, details and full enrichment with a budget separate from discovery.

#### Scenario: Enrichment-only resume
- **WHEN** discovery budget is zero and pending details have an enrichment budget
- **THEN** only enrichment work runs

#### Scenario: Offline snapshot
- **WHEN** both work budgets are zero
- **THEN** cached results export without opening Chrome

### Requirement: Public resource association
Full enrichment SHALL attach available hours, breadcrumbs, photos, reviews, branches, similar places and related categories to their source place.

#### Scenario: Related place list
- **WHEN** similar places are observed during enrichment
- **THEN** they remain related references rather than new matches for the original query

### Requirement: Bounded pagination
Photo and review collection SHALL respect resource page/work limits and preserve explicit truncation and continuation state.

#### Scenario: Page cap
- **WHEN** a collection reaches its configured page limit
- **THEN** saved records remain and truncation is visible

#### Scenario: Raised limit
- **WHEN** the same checkpoint is resumed with a higher page limit
- **THEN** additional pages continue without rereading completed cached pages

### Requirement: Refresh merge rules
Enrichment SHALL retain useful accumulated contacts while replacing stale time-sensitive hours/status and merging reviews by stable identity.

#### Scenario: Fresh hours absent
- **WHEN** a new detail observation supplies no previously cached hours
- **THEN** stale hours are cleared rather than represented as current

#### Scenario: Repeated review
- **WHEN** a later capture updates the same review ID
- **THEN** one merged review remains with preserved provenance

### Requirement: Unavailable resources
An unavailable 404/410 enrichment target SHALL be reported without blocking collection for other places.

#### Scenario: Deleted place
- **WHEN** one detail target returns 404
- **THEN** the failure is recorded and remaining place jobs can proceed


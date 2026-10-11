# google-api Specification

## Purpose

Provide bounded Google Maps CLI and loopback HTTP search, geographic catalogs and browser readiness.

## Requirements
### Requirement: Local HTTP controls
The Google API SHALL provide POST /search, GET /healthz, GET /countries, GET /regions, GET /provinces and the local index with validated provider controls.

#### Scenario: Global search request
- **WHEN** a valid country/state query is posted
- **THEN** resolved country and region metadata are returned with the compatibility province field

### Requirement: Pre-browser validation
The API SHALL reject invalid query, geographic, ranking and operational parameters before search and cap each HTTP action budget at 2000.

#### Scenario: Invalid nearby policy
- **WHEN** nearby is requested without valid origin coordinates
- **THEN** HTTP 400 is returned without touching the searcher

### Requirement: Cached output
Zero discovery/enrichment budgets SHALL return compatible cached results without browser navigation, applying requested ranking offline.

#### Scenario: Cached ranking
- **WHEN** a saved checkpoint is requested with zero work budgets and title ranking
- **THEN** stored places return alphabetically without live source work

### Requirement: Partial response semantics
Google SHALL expose partial records using CLI exit 2 and HTTP 429/403 for blocked results or 502 for other partial errors, retaining cooldown retry timing.

#### Scenario: Consent blocked HTTP
- **WHEN** the source requires consent during a search
- **THEN** the blocked response contains the retained partial result

#### Scenario: Bounded normal run
- **WHEN** a normal budget-limited run finishes
- **THEN** HTTP 200 or CLI exit 0 describes that bounded run

### Requirement: Health scope
Health SHALL validate Chrome CDP metadata and inspect the shared browser lane, returning 503 for unavailable/invalid Chrome without claiming Google access authorization.

#### Scenario: Invalid metadata
- **WHEN** the endpoint responds but is not valid Chrome CDP metadata
- **THEN** health is unavailable

#### Scenario: Browser busy
- **WHEN** Chrome is valid but a crawl owns the lane
- **THEN** health reports the occupied lane

### Requirement: Atomic file export
Google CLI file output SHALL atomically replace a synced complete JSON file with mode 0600, preserving the previous export if replacement fails.

#### Scenario: Failure before replace
- **WHEN** serialization/write fails before replacing the target
- **THEN** the prior export remains intact


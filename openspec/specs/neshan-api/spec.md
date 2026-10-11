# neshan-api Specification

## Purpose

Expose Neshan CLI/library and loopback HTTP search with validated inputs and honest partial results.

## Requirements
### Requirement: Local API surface
The Neshan service SHALL provide search, health and province listing on a loopback listener with Iran as the default search scope.

#### Scenario: Default search
- **WHEN** a valid query is posted without a province or bounds
- **THEN** the configured Iran search runs

#### Scenario: Province listing
- **WHEN** GET /provinces is requested
- **THEN** the local bilingual province catalog is returned

### Requirement: Preflight validation
HTTP search SHALL validate scope, query and operational controls before accessing Chrome and cap each HTTP work budget at 2000.

#### Scenario: Invalid budget
- **WHEN** an oversized or malformed budget is posted
- **THEN** HTTP 400 is returned without browser work

#### Scenario: Filesystem path injection
- **WHEN** a client tries to select a checkpoint filesystem path
- **THEN** the HTTP interface does not permit arbitrary path selection

### Requirement: CLI output channels
The CLI SHALL emit accumulated result JSON on stdout or its selected output and diagnostics/progress on stderr.

#### Scenario: Partial source error
- **WHEN** a run has saved records and a source failure
- **THEN** JSON still contains the records and the CLI exits 2

#### Scenario: Normal budget stop
- **WHEN** a configured budget ends normally
- **THEN** the CLI exits 0 without claiming completeness

### Requirement: HTTP partial errors
HTTP search SHALL return retained partial results with 429 and Retry-After for rate limiting, 502 for other partial upstream errors, and 200 for normal bounded completion.

#### Scenario: Cooldown response
- **WHEN** search stops on a saved rate limit
- **THEN** the response includes retry timing and available records

### Requirement: Serialized search handler
The HTTP service SHALL serialize live browser search work.

#### Scenario: Parallel posts
- **WHEN** two valid searches arrive concurrently
- **THEN** their source work does not overlap


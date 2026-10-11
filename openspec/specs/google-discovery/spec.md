# google-discovery Specification

## Purpose

Collect Google Maps candidates through controlled UI searches and recognized public response/DOM observations.

## Requirements
### Requirement: UI managed search
Google discovery SHALL use normal UI navigation/scrolling with source-managed geographic and continuation parameters rather than replaying private RPC requests.

#### Scenario: Query response correlation
- **WHEN** responses for different searches arrive during a submitted query
- **THEN** only the matching observed search contributes candidates

### Requirement: Validated fallbacks
Discovery SHALL use validated initialization-state or public DOM identity fallbacks when recognized search framing is absent and expose shape warnings.

#### Scenario: Single-place redirect
- **WHEN** an exact business query redirects directly to its public place page
- **THEN** the public URL identity/coordinates can form a minimal candidate

#### Scenario: Malformed optional data
- **WHEN** an optional field drifts or has nonfinite coordinates
- **THEN** invalid values are rejected with sanitized diagnostics

### Requirement: Action budgets
Google discovery SHALL count controlled search opens and result-list scrolls as actions, separately from observed data-response counts.

#### Scenario: Prefetch batches
- **WHEN** one UI action triggers multiple source response batches
- **THEN** the action budget counts one action and records observed batches separately

### Requirement: Bounded tile work
Search SHALL enforce configured batch/scroll limits, refine only tiles with local matches, and retain pending work after an action cutoff.

#### Scenario: Outside-only results
- **WHEN** a tile is filled only with outside-tile matches
- **THEN** it is not refined for local density

#### Scenario: Interrupted tile replay
- **WHEN** a tile stops at the action budget
- **THEN** resume can reopen it from the beginning while deduplicating retained records

### Requirement: Empty result observation
Recognized English/Persian no-results UI SHALL produce an empty bounded result without a fabricated error or completeness claim.

#### Scenario: Persian empty search
- **WHEN** the rendered UI displays the recognized Persian cannot-find message
- **THEN** zero matching places are reported successfully

### Requirement: Discovery ordering metrics
Yield and breadth policies SHALL preserve planned work and report available per-depth/action yield and capture-source diagnostics.

#### Scenario: High-yield tile children
- **WHEN** yield ordering compares tiles at the same depth
- **THEN** higher observed local yield can be prioritized without deleting low-yield children


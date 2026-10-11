# telegram-search-jobs Specification

## Purpose

Run bounded serialized city searches with durable per-user quota, cancellation and partial-result recovery.

## Requirements
### Requirement: Allowed city searches
The Mini App SHALL accept literal 1–200 character queries only for Tehran, Dubai and Istanbul with server-controlled approximate urban rectangles intersected with their regional masks.

#### Scenario: Other city
- **WHEN** an unsupported city is selected
- **THEN** under-construction feedback is returned without spending a turn

#### Scenario: Query mentions another place
- **WHEN** a Dubai query text mentions Tehran
- **THEN** Dubai remains the search area

### Requirement: Atomic lifetime quota
Each Telegram user SHALL have five accepted lifetime searches and normally at most one accepted search per 600 seconds, persisted atomically.

#### Scenario: Duplicate concurrent submit
- **WHEN** two requests compete to reserve the same user's next search
- **THEN** only one job/turn is accepted

#### Scenario: Failure after acceptance
- **WHEN** a source fails after a job is accepted
- **THEN** the spent lifetime turn remains spent

#### Scenario: Quota after retention
- **WHEN** old jobs are deleted or the service restarts
- **THEN** the user's lifetime usage remains

### Requirement: Bounded serial queue
The service SHALL permit at most four queued/running searches globally and one outstanding search per user, using one serial crawl worker.

#### Scenario: Queue full
- **WHEN** a valid submission arrives while four jobs are outstanding
- **THEN** it is rejected without quota use

### Requirement: Server-controlled budgets
Accepted searches SHALL use bounded server defaults of 100 discovery and 400 enrichment UI actions with normal source pacing and no caller-supplied CDP, bounds or filesystem paths.

#### Scenario: Arbitrary crawler flag
- **WHEN** a client tries to increase budgets or choose a CDP URL
- **THEN** the restricted interface does not grant those controls

### Requirement: Execution and no-new-location deadlines
Running searches SHALL stop after 900 execution seconds or 300 seconds since the last new unique place, preserving available checkpoint results.

#### Scenario: Enrichment heartbeat only
- **WHEN** enrichment continues without a new unique location for five minutes
- **THEN** the no-new-location deadline stops the job

#### Scenario: Continuous discovery
- **WHEN** new places keep resetting the idle clock
- **THEN** the total 15-minute execution deadline still applies

### Requirement: Owned stop and cleanup
Stop SHALL cancel an owned queued/running job, flush retained results and release its cooldown only after cleanup, without refunding the lifetime turn.

#### Scenario: Next term after stop
- **WHEN** cleanup completes for a stopped job and a lifetime turn remains
- **THEN** another term can be accepted immediately

#### Scenario: Repeated terminal stop
- **WHEN** Stop is repeated on an old terminal job after a new search exists
- **THEN** the later search quota/cooldown is not changed

### Requirement: Restart and retention
Jobs/results SHALL survive service restarts; interrupted jobs SHALL be labelled interrupted without silently receiving a new crawl budget, and finished jobs older than seven days SHALL be eligible for startup cleanup.

#### Scenario: Restart mid-search
- **WHEN** the service restarts while a job was running
- **THEN** available results remain and the job is explicitly interrupted


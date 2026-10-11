## MODIFIED Requirements

### Requirement: Durable policy ownership
The mandatory workflow rule and owner agency-crawler rules for shared ABC compliance, known-profile Playwright/CDP observation and efficient CPU/memory-conscious collection SHALL remain in root repository instructions and project context outside generated files/legacy marker blocks.

#### Scenario: Generated skills refresh
- **WHEN** OpenSpec-generated integration files are later regenerated
- **THEN** the root project rule and project artifacts remain durable

#### Scenario: Future agency work
- **WHEN** a later agent begins an agency implementation or debugging change
- **THEN** root instructions and OpenSpec context expose the mandatory shared contract, source observation strategy and resource-efficiency rules before dependent work

## ADDED Requirements

### Requirement: Efficient agency collection planning and verification
Agency crawler implementation and runtime debugging changes SHALL document evidence-based transport choices and memory/CPU management before dependent implementation. Recurring collection SHALL prefer efficient verified HTTP/API requests and parsing over Selenium or full-page/headful browser automation where the source supports them. Necessary browser work SHALL have an observed justification, the smallest feasible scope and bounded owned resources. Plans SHALL bound concurrency, queues, payload retention, request/pagination budgets, timeouts and retries; preserve pacing and resumability; and avoid redundant full scans. Verification SHALL report the representative workload, request count, concurrency, elapsed time, available peak-memory/CPU observations and measurement limitations without inventing performance guarantees. Existing Google/Neshan browser transport contracts SHALL remain unchanged by this agency policy.

#### Scenario: Request-based collection available
- **WHEN** known-profile CDP observation confirms the agency's required facts can be collected through direct HTTP/API requests
- **THEN** the recurring collector uses those requests with connection reuse, bounded work and incremental persistence, and documents its resource verification

#### Scenario: Browser work required
- **WHEN** observation shows that a required source operation cannot be collected correctly through the verified request-based path
- **THEN** the design records the reason and bounds the smallest necessary attached-browser work while preserving the operator session

#### Scenario: Resource-heavy implementation proposed
- **WHEN** a crawler design would retain full archives in memory, create unbounded tasks/tabs or repeatedly rescan unchanged source data
- **THEN** the plan is revised before implementation to use bounded batches/streaming, controlled concurrency and checkpoint/cache reuse where valid

#### Scenario: Limited performance measurement
- **WHEN** a verification environment cannot provide a reliable memory or CPU measurement
- **THEN** available workload/resource observations and the missing measurement are reported explicitly without treating the missing measurement as a pass or a performance guarantee

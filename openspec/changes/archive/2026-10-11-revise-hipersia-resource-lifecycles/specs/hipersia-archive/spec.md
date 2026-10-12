## MODIFIED Requirements

### Requirement: Hipersia bounded resumable archive
The provider SHALL use bounded paced pooled requests for verified public HTML, obey public robots rules, and incrementally store sanitized immutable evidence and retryable detail checkpoints in an isolated private archive. Resume SHALL reuse successful details and complete discovery unless explicit refresh is requested. Status and integrity verification SHALL be read-only. Collection SHALL lazily own and close its client and tasks, validate initial URLs and redirects, and enforce explicit response-byte, decoded HTML complexity, connection, worker, pending frontier, pagination, request and overall-time limits. Budget-interrupted work SHALL remain resumable with partial status. Discovery refresh SHALL stage validated inventories before atomically replacing membership; unexpected markup or failed requests SHALL NOT be recorded as successful empty inventories. Parser-version/checksum checkpoints SHALL permit selective offline extraction independently of immutable captures and normalization checkpoints.

#### Scenario: Detail failure and resume
- **WHEN** one detail fails after other details have been saved
- **THEN** successful snapshots survive, the failed detail remains retryable and resume skips completed details

#### Scenario: Sensitive irrelevant content
- **WHEN** source HTML includes scripts, form/session data or bank-account tables
- **THEN** those fields are excluded from retained public tour snapshots and exports

#### Scenario: Corrupt snapshot
- **WHEN** an archived snapshot no longer matches its stored content checksum
- **THEN** verification reports failure rather than certifying the archive

#### Scenario: Interrupted staged refresh
- **WHEN** discovery fails, drifts or reaches a request, time or frontier budget during refresh
- **THEN** previous committed membership is preserved and saved page work remains retryable without claiming complete coverage

#### Scenario: Recognized empty inventory
- **WHEN** a recognized native listing explicitly reports zero cards and has no malformed candidate cards
- **THEN** it may commit an empty inventory, while missing or ambiguous markup remains failed or partial

#### Scenario: Offline parser upgrade
- **WHEN** the parser version changes for saved public evidence
- **THEN** extraction is selectively recomputed without HTTP or Chrome and original capture checksums and observation times remain intact

#### Scenario: Idle and cancelled lifecycle
- **WHEN** a resume needs no upstream work or collection is cancelled or timed out
- **THEN** idle access creates no HTTP client and interruption closes owned clients and joins owned workers while retaining resumable checkpoints

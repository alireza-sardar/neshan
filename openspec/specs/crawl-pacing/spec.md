# crawl-pacing Specification

## Purpose

Coordinate browser access and preserve provider rate-limit state across invocations.

## Requirements
### Requirement: Shared browser lane
Neshan and Google live crawls SHALL serialize access to the same browser lane across queries and equivalent loopback endpoint aliases.

#### Scenario: Concurrent different queries
- **WHEN** another live crawl owns port 9339
- **THEN** the next crawl reports browser busy without concurrent source actions

### Requirement: Provider pacing
Controlled Neshan requests and Google UI actions SHALL respect their configured minimum spacing and persisted adaptive delay.

#### Scenario: Elevated Google delay
- **WHEN** 30 successful actions follow an elevated delay
- **THEN** delay decreases gradually toward the configured minimum

### Requirement: Retry-After cooldown
Rate-limit handling SHALL respect Retry-After and preserve cooldown timestamps across process restarts.

#### Scenario: Neshan 429
- **WHEN** a Neshan request returns 429
- **THEN** a cooldown of at least 60 seconds and increased pacing apply

#### Scenario: Saved cooldown preflight
- **WHEN** a new run starts before the cooldown expires with insufficient wait budget
- **THEN** it retains data without consuming a Google UI action or opening Neshan Chrome work

### Requirement: Bounded retries
Transient retries and waiting SHALL stop at configured retry/wait budgets and expose partial output with retry information.

#### Scenario: Retry exhausted
- **WHEN** network/server errors continue beyond the retry allowance
- **THEN** the run stops explicitly and preserves unfinished work


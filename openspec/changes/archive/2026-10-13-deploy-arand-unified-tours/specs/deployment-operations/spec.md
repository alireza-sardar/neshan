## MODIFIED Requirements

### Requirement: Scheduled current tour refresh
Tour refresh SHALL run on the configured six-hour user timer, defer while Maps jobs are active, and refresh each enabled agency with a bounded source-specific command. One agency's failure SHALL be reported without preventing another agency's refresh; stale offers SHALL age out under the catalog's eligibility rule.

#### Scenario: Maps job active
- **WHEN** the timer fires during an active Maps search
- **THEN** refresh defers without interrupting that job

#### Scenario: Refresh fails
- **WHEN** the source refresh cannot complete
- **THEN** raw archives remain and public stale listings age out after 24 hours

#### Scenario: One agency fails
- **WHEN** Arand refresh fails but Tahagasht refresh succeeds, or vice versa
- **THEN** the successful agency persists its new facts, the failed agency is reported, and the timer reports a partial failure

## ADDED Requirements

### Requirement: Compatible staged tour deployment
A deployment that changes the offer-search projection interpretation SHALL verify the matching reader and catalog on a private staged copy before replacing the live catalog. It SHALL preserve a rollback copy, defer the Telegram restart while Maps jobs are active, and check the public shell plus authenticated or isolated v2 search health after restart.

#### Scenario: Projection version changes
- **WHEN** a new Tours reader requires a different stored projection version
- **THEN** the compatible projection is built and verified before the service restarts against it

#### Scenario: Failed preflight
- **WHEN** source recapture, projection build, or staged health checks fail
- **THEN** the existing live catalog and running service are left intact

#### Scenario: Failed post-deploy check
- **WHEN** the service or Tours health check fails after restart
- **THEN** the rollback copy and prior reader/enablement settings remain available for recovery

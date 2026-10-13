## MODIFIED Requirements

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

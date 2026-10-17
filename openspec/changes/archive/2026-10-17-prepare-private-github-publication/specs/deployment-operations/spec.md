## MODIFIED Requirements

### Requirement: Credential storage
Bot deployment SHALL keep its token in the external protected environment file and disable token-bearing request logging. Deployment diagnostics that sign a Telegram test identity SHALL require a positive decimal TELEGRAM_DEPLOY_TEST_USER_ID from the same private environment file, SHALL NOT embed a deployment identity or use a source-code fallback, and SHALL fail with value-free configuration errors before live work if the identity is absent or invalid. Configuration documentation SHALL use placeholders rather than actual identifiers.

#### Scenario: Unit generation
- **WHEN** systemd units are generated
- **THEN** they reference the protected environment file without embedding its contents

#### Scenario: Explicit test identity
- **WHEN** an authorized deployment diagnostic has a valid private test identity and token
- **THEN** it signs that configured identity using the existing authentication protocol without logging its value

#### Scenario: Missing or invalid test identity
- **WHEN** a deployment diagnostic lacks a positive decimal private test identity
- **THEN** it reports the required configuration key without its value and performs no live checks or source-code fallback

## ADDED Requirements

### Requirement: Repository runtime data boundary
The repository SHALL document its owner-approved GitHub clone location and exclude local worktrees and runtime var data from source control. Deployment environment files, credentials and normalized/raw catalogs SHALL remain private outside committed source.

#### Scenario: Local workspace and runtime files
- **WHEN** local worktrees, var data or deployment environment files are present
- **THEN** normal source-control staging SHALL ignore the configured worktree/var/env locations and the repository note SHALL direct operators to keep catalogs and private configuration uncommitted

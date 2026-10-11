# deployment-operations Specification

## Purpose

Operate the local Telegram service, bot/tunnel integration and scheduled catalog refresh with explicit deployment limits.

## Requirements
### Requirement: Local restricted exposure
Deployment SHALL expose the restricted Mini App through HTTPS while keeping unrestricted crawler APIs and CDP on loopback.

#### Scenario: Tunnel request
- **WHEN** a public client reaches the Mini App hostname
- **THEN** it receives the restricted app routes rather than unrestricted Maps flags/CDP

### Requirement: Temporary URL publication
Tunnel integration SHALL publish the current Quick Tunnel URL and update/verify the Telegram menu when it changes.

#### Scenario: New tunnel hostname
- **WHEN** a restarted tunnel supplies a new public URL
- **THEN** the local URL record and bot menu are updated

#### Scenario: Old inline link
- **WHEN** a user opens an old pinned hostname
- **THEN** the deployment documentation directs them to the current menu or a fresh /start reply

### Requirement: Bot entry and webhook preservation
The bot SHALL provide its menu and /start launch button and preserve an existing webhook rather than deleting another integration's setup.

#### Scenario: Existing webhook
- **WHEN** polling detects a configured webhook
- **THEN** the conflict is reported without deleting it

### Requirement: Credential storage
Bot deployment SHALL keep its token in the external protected environment file and disable token-bearing request logging.

#### Scenario: Unit generation
- **WHEN** systemd units are generated
- **THEN** they reference the protected environment file without embedding its contents

### Requirement: Scheduled current tour refresh
Tour refresh SHALL run on the configured six-hour user timer, defer while Maps jobs are active, refresh categories and then import the archive.

#### Scenario: Maps job active
- **WHEN** the timer fires during an active Maps search
- **THEN** refresh defers without interrupting that job

#### Scenario: Refresh fails
- **WHEN** the source refresh cannot complete
- **THEN** raw archives remain and public stale listings age out after 24 hours

### Requirement: Operator browser preservation
Deployment tools SHALL preserve an already running operator Chrome unless managing the explicitly selected browser service is intended.

#### Scenario: Manual Chrome owns CDP
- **WHEN** Chrome was started manually on port 9339
- **THEN** the documented deployment omits browser management and uses that existing session

### Requirement: Operational limits
Deployment documentation SHALL state that the host, network, user services and graphical Chrome must remain available and a Quick Tunnel is not durable cloud hosting.

#### Scenario: Acceptance evidence
- **WHEN** a public smoke check succeeds
- **THEN** its report does not promise uptime or native Telegram phone-client behavior


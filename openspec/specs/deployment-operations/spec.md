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
Tunnel integration SHALL publish the current HTTPS URL for the configured provider with an accurate `temporary` flag and update/verify the Telegram menu when the URL changes. The omitted provider setting SHALL preserve Cloudflare Quick Tunnel behavior.

#### Scenario: New tunnel hostname
- **WHEN** a restarted tunnel supplies a new public URL
- **THEN** the local URL record and bot menu are updated

#### Scenario: Old inline link
- **WHEN** a user opens an old pinned hostname
- **THEN** the deployment documentation directs them to the current menu or a fresh /start reply

#### Scenario: Cloudflare default
- **WHEN** no provider is configured and Cloudflare Quick Tunnel emits its public hostname
- **THEN** the supervisor publishes that HTTPS URL with `temporary: true`

#### Scenario: Tailscale serving
- **WHEN** Tailscale Funnel reports that it serves the current node's HTTPS hostname
- **THEN** the supervisor atomically publishes that hostname with `temporary: false`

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
Deployment documentation SHALL state that the host, network, user services and graphical Chrome must remain available; a Quick Tunnel is not durable cloud hosting, and Tailscale Funnel's stable hostname still depends on the host, tailnet permissions and public service availability. It SHALL document the supported Funnel public ports and local target exposure.

#### Scenario: Acceptance evidence
- **WHEN** a public smoke check succeeds
- **THEN** its report does not promise uptime or native Telegram phone-client behavior

#### Scenario: Funnel operating instructions
- **WHEN** an operator selects Tailscale Funnel
- **THEN** the documentation gives the one-time tailnet/operator setup, foreground supervision, local target port, supported public ports and Cloudflare rollback setting

### Requirement: Selected tunnel lifecycle
The tunnel supervisor SHALL start only the selected HTTPS provider, supervise its foreground child, remove its published URL when that child exits or the supervisor stops, and retry boundedly after a failure. It SHALL NOT silently switch providers after Tailscale enablement or permission failure.

#### Scenario: Funnel DNS name
- **WHEN** Tailscale status reports a valid `Self.DNSName` ending in a trailing dot
- **THEN** the supervisor uses that node name without the trailing dot for its HTTPS URL

#### Scenario: Funnel not enabled
- **WHEN** the Funnel CLI reports missing enablement or permission
- **THEN** the supervisor logs a safe, actionable warning and retries with backoff without publishing an unconfirmed URL or launching Cloudflare

#### Scenario: Child exit
- **WHEN** the serving child exits
- **THEN** the supervisor removes `public-url.json` and retries the configured provider


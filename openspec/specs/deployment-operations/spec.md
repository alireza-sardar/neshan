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

### Requirement: Scheduled current tour refresh
Tour refresh SHALL run on a reboot-safe configured six-hour user timer, including a prompt post-boot or missed-calendar activation, defer while Maps jobs are active, and refresh each enabled agency with a bounded source-specific command. The refresh SHALL retain its single-instance guard. The Dalahoo step SHALL refresh every primary-listed candidate within its configured budget, reuse valid detail and sitemap captures, and SHALL report incomplete listed-candidate coverage or exhausted budgets as failure. One agency's failure SHALL be reported without preventing another agency's refresh; stale offers SHALL age out under the catalog's eligibility rule.

#### Scenario: Maps job active
- **WHEN** the timer fires during an active Maps search
- **THEN** refresh defers without interrupting that job

#### Scenario: Refresh fails
- **WHEN** the source refresh cannot complete
- **THEN** raw archives remain and public stale listings age out after 24 hours

#### Scenario: One agency fails
- **WHEN** Arand, Dalahoo or Tahagasht refresh fails while another enabled agency succeeds
- **THEN** the successful agency persists its new facts, the failed agency is reported, and the timer reports a partial failure

#### Scenario: Dalahoo listed cohort refresh
- **WHEN** Dalahoo is enabled and its primary listings return within the configured work budget
- **THEN** the timer checks each listed candidate's owned detail evidence and updates its normalized current-offer facts without collecting historical sitemap-only trip details

#### Scenario: Dalahoo bounded refresh is incomplete
- **WHEN** the listed cohort exceeds the candidate, request or time budget, or a candidate fails
- **THEN** the Dalahoo step reports failure and does not claim complete current-offer coverage

#### Scenario: Host reboots after the last refresh
- **WHEN** the user timer is activated after boot or a calendar run was missed while the host was off
- **THEN** a bounded refresh is scheduled promptly instead of waiting another six hours from activation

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

### Requirement: Repository runtime data boundary
The repository SHALL document its owner-approved GitHub clone location and exclude local worktrees and runtime var data from source control. Deployment environment files, credentials and normalized/raw catalogs SHALL remain private outside committed source.

#### Scenario: Local workspace and runtime files
- **WHEN** local worktrees, var data or deployment environment files are present
- **THEN** normal source-control staging SHALL ignore the configured worktree/var/env locations and the repository note SHALL direct operators to keep catalogs and private configuration uncommitted

### Requirement: Gated bounded Alibaba refresh
The scheduled Tours refresh SHALL run Alibaba only when its registry gate is enabled. It SHALL use the provider's reviewed current group cohort and exact source-listed date + stay-length scopes across the reviewed routes for the complete 30-day horizon, using the evidenced two-adult party. It SHALL shard those scopes across four six-hour runs so every published scope receives positive completed evidence within 24 hours. It SHALL remain single-flight, paced at no less than 0.9 seconds between requests, and bounded to 300 requests, 1200 seconds, 4 MiB per response and 96 MiB decoded bytes. Completed empty windows SHALL remain distinct from failed or incomplete windows, and all public eligibility SHALL remain subject to the 24-hour freshness ceiling.

#### Scenario: Alibaba gate is off
- **WHEN** `ALIBABA_TOURS_ENABLED` is absent or not `1`
- **THEN** the scheduled refresh does not invoke the Alibaba provider

#### Scenario: Alibaba scheduled cohort succeeds
- **WHEN** the gate is enabled and every reviewed group/package source unit completes within the bounds
- **THEN** the scheduler reports Alibaba refreshed and the crawler persists the current and rejected evidence independently

#### Scenario: Alibaba window fails
- **WHEN** any planned route/date window drifts, fails or remains incomplete
- **THEN** the scheduler reports Alibaba source failure without preventing other agency refreshes or turning the failed window into empty availability


## MODIFIED Requirements

### Requirement: Temporary URL publication
Tunnel integration SHALL publish the current HTTPS URL for the configured provider with an accurate `temporary` flag, externally verify that URL before replacing a previously published URL, and update/verify the Telegram menu when the URL changes. The omitted provider setting SHALL preserve Cloudflare Quick Tunnel behavior.

#### Scenario: New tunnel hostname
- **WHEN** a restarted tunnel supplies a new externally healthy public URL
- **THEN** the local URL record is atomically replaced and the bot menu is updated and verified

#### Scenario: Old inline link
- **WHEN** a user opens an old pinned hostname
- **THEN** the deployment documentation directs them to the current menu or a fresh /start reply

#### Scenario: Cloudflare default
- **WHEN** no provider is configured and Cloudflare Quick Tunnel emits its public hostname
- **THEN** the supervisor publishes that externally healthy HTTPS URL with `temporary: true`

#### Scenario: Tailscale serving
- **WHEN** Tailscale Funnel reports that it serves the current node's HTTPS hostname
- **THEN** the supervisor atomically publishes that hostname with `temporary: false`

### Requirement: Selected tunnel lifecycle
The tunnel supervisor SHALL start only the selected HTTPS provider, supervise its foreground child, remove its published URL when that child exits or the supervisor stops, and retry boundedly after a failure. It SHALL NOT silently switch providers after Tailscale enablement or permission failure. It SHALL probe the currently published URL with bounded DNS and HTTPS checks, and recover only its provider child when consecutive failures meet the configured incident threshold.

#### Scenario: Funnel DNS name
- **WHEN** Tailscale status reports a valid `Self.DNSName` ending in a trailing dot
- **THEN** the supervisor uses that node name without the trailing dot for its HTTPS URL

#### Scenario: Funnel not enabled
- **WHEN** the Funnel CLI reports missing enablement or permission
- **THEN** the supervisor logs a safe, actionable warning and retries with backoff without publishing an unconfirmed URL or launching Cloudflare

#### Scenario: Child exit
- **WHEN** the serving child exits
- **THEN** the supervisor removes `public-url.json` and retries the configured provider

#### Scenario: Published hostname becomes unhealthy
- **WHEN** the published hostname repeatedly fails bounded DNS and HTTPS checks while its provider child remains alive
- **THEN** the supervisor rate-limits recovery, terminates and restarts only that child, and publishes a replacement only after it passes the external check

#### Scenario: Recovery reaches cooldown
- **WHEN** child recovery reaches its configured restart limit in the rolling incident window
- **THEN** the supervisor removes the stale URL, enters cooldown, records a safe incident event, and sends at most one owner-only alert without restarting another service

### Requirement: Minimal public tunnel health endpoint
The Mini App SHALL expose an unauthenticated `GET /healthz` endpoint that returns only `200 {"ok": true}` and performs no user, session, catalog, crawler, or rate-limit work. The tunnel supervisor SHALL use this endpoint only through the published public URL for bounded external health checks.

#### Scenario: Tunnel health probe
- **WHEN** the supervisor probes a published public URL
- **THEN** it resolves the hostname and requests `/healthz` within the configured DNS and HTTPS timeouts without sending user credentials or invoking application work

#### Scenario: Direct health request
- **WHEN** a caller requests `/healthz`
- **THEN** the endpoint returns `200 {"ok": true}` without creating a session or querying the catalog

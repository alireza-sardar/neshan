## MODIFIED Requirements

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

### Requirement: Operational limits
Deployment documentation SHALL state that the host, network, user services and graphical Chrome must remain available; a Quick Tunnel is not durable cloud hosting, and Tailscale Funnel's stable hostname still depends on the host, tailnet permissions and public service availability. It SHALL document the supported Funnel public ports and local target exposure.

#### Scenario: Acceptance evidence
- **WHEN** a public smoke check succeeds
- **THEN** its report does not promise uptime or native Telegram phone-client behavior

#### Scenario: Funnel operating instructions
- **WHEN** an operator selects Tailscale Funnel
- **THEN** the documentation gives the one-time tailnet/operator setup, foreground supervision, local target port, supported public ports and Cloudflare rollback setting

## ADDED Requirements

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

## Context

On 2026-10-27 the Cloudflare Quick Tunnel's published hostname became
unresolvable while `cloudflared` stayed alive. The user unit produced 195 retry
signals between 03:34 and 10:59 UTC and did not produce a child-exit signal.
No new URL was published until the tunnel unit was restarted. The existing
supervisor already starts one selected foreground provider child, atomically
writes `public-url.json`, and the bot updates `setChatMenuButton` when that URL
changes.

The source remains owner-approved across agency sites; this change concerns
only the Mini App's own public endpoint. It does not read or record cookies,
authorization headers, Cloudflare credentials, Tailscale credentials, Telegram
owner IDs, or personal data.

## Goals / Non-Goals

**Goals:**

- Detect that the currently published HTTPS URL is unusable even if its child
  process remains alive.
- Recover only the tunnel provider child, publish the replacement atomically,
  and rely on the existing bot path to update and verify the menu.
- Bound probes, restarts, logs and owner alerts to avoid flapping.
- Give an operator actionable recovery state without exposing tunnel tokens or
  private owner identifiers.

**Non-Goals:**

- Restart `neshan-telegram`, the Mini App, Chrome, or any crawler.
- Auto-switch from Cloudflare Quick Tunnel to named Cloudflare Tunnel or
  Tailscale Funnel.
- Recover an already-open Mini App on an old dead origin; browser security and
  DNS failure prevent an in-place redirect.

## Decisions

### Controller-chosen health endpoint and thresholds

The controller selected a dedicated unauthenticated `GET /healthz` endpoint.
It returns only `200 {"ok": true}`, consumes no user/session/catalog data, and
does not rate-limit real users. The tunnel supervisor owns a small health task
for the URL it has successfully published. Every 60 seconds it resolves the
hostname with a 3-second bound and performs a 5-second HTTPS `GET` through that
public URL. It does not use credentials or follow cross-origin redirects. A
probe is healthy only when DNS resolves and `/healthz` returns the expected
successful response.

The child stdout/stderr parser also records connection-retry signals, but a log
line alone never triggers recovery. Recovery requires either three consecutive
failed external probes after a 90-second startup grace period, or two failed
probes plus a persistent child connection-retry signal. This avoids treating a
brief resolver error or initial Quick Tunnel startup as a fault.

### Recovery boundary

On a qualified failure, the supervisor removes the stale URL record, terminates
only its own provider child with a 10-second graceful wait and a 5-second forced
wait, then follows the existing provider-start path. It never invokes systemd,
the bot service, or the app service. A new public URL is accepted only after its
startup confirmation and external probe succeed. Existing atomic temporary-file
replacement publishes the new record; the existing bot menu updater then
updates and verifies `setChatMenuButton`.

At most three automatic child restarts may occur in a rolling 30-minute window.
After that, recovery enters a 30-minute cooldown, retains no stale URL, and
emits one owner alert. Exponential restart backoff begins at 15 seconds and is
capped at five minutes. Events contain provider, anonymized result class,
timestamps, attempt count and duration only.

### User experience and controller-chosen alerting

An already loaded old Mini App origin cannot be repaired from the server after
the hostname becomes NXDOMAIN. The replacement menu button and `/start` launch
path point to the new URL after atomic publication. The app error state and
operator runbook instruct users to reopen from the menu or request a fresh
`/start` message.

Owner alerting is implemented but disabled by default. It activates only when
`NESHAN_TUNNEL_ALERT_CHAT_ID` is present in deployment configuration. The
implementation never reads or prints `bot.env`, a bot token, or the complete
chat ID; safe logs contain an anonymized result class and at most the final
three ID digits. It emits at most one alert per incident/cooldown. Alert
delivery failure is recorded as a safe status and never blocks recovery.

### Provider alternatives

Named Cloudflare Tunnel offers a durable hostname but requires owner-managed
Cloudflare credentials and a configuration decision; the implementation must
not read, print, or infer those credentials. Tailscale Funnel already has a
provider selector and stable hostname support, but depends on tailnet
enablement, operator permissions and host availability. The provider selector
remains explicit: health failure never silently changes providers.

## Risks / Trade-offs

- **External probe false positives** → startup grace, consecutive thresholds,
  bounded DNS/HTTPS timeouts and restart-rate limits.
- **Cloudflare incident or local network outage** → cooldown prevents a restart
  loop; the owner alert reports the incident state.
- **Replacement URL is visible before it works** → retain current atomic
  publication only after provider startup and public health confirmation.
- **Old menu/inline URLs remain stale** → users must relaunch through the
  updated menu or a fresh `/start`; document this limitation.
- **Probe endpoint becomes expensive** → use a fixed health endpoint with no
  user work, one task and no concurrent overlapping probes.

## Test and verification plan

Use a fake foreground cloudflared fixture and injected DNS/HTTPS transports to
simulate NXDOMAIN, HTTPS stall, transient probe failure, repeated child retry
logs, successful replacement URL, cooldown and alert deduplication. Assert
that recovery terminates only the fake child, writes state atomically, requests
the menu update, and never starts the bot/app service. Exercise named-provider
and Funnel failure paths to prove no provider fallback.

Run unit tests and a local loopback fake-health integration test against a
private state directory. Production verification is read-only: observe state,
health events and the menu update after a future planned tunnel refresh; do not
restart production as part of test execution.

## Migration and rollback

Ship the recovery supervisor enabled for the selected Cloudflare Quick Tunnel.
Roll back by restoring the prior tunnel supervisor; existing provider
supervision, atomic publication and menu behavior continue. Persistent
incident/event state uses a bounded local file that can be safely ignored after
rollback.

## Open questions

- What safe human-readable incident and cooldown alert wording should the owner
  receive when alerting is enabled?

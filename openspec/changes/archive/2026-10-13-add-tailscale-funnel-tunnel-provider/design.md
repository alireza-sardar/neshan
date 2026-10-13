## Context

`telegram_tunnel.py` currently supervises `cloudflared tunnel` and atomically writes `var/telegram/public-url.json` when it sees a Quick Tunnel URL. `telegram_bot.public_url` and public check scripts validate or use any HTTPS hostname; no `trycloudflare.com` assumption exists there. The installed Tailscale 1.104.1 CLI documents `tailscale funnel <local-port>` as foreground by default. Its official example prints `Available on the internet:` followed by the node HTTPS URL and stays active until interrupted. The local `tailscale status --json` reports `Self.DNSName=sapo-nuc14rvk-b.tailc5f111.ts.net.`. Owner-controlled HTTPS/Funnel permission enablement is in progress.

## Goals / Non-Goals

**Goals:** A selected, supervised Tailscale Funnel publishes a stable HTTPS URL only after a serving signal; Cloudflare Quick Tunnel remains the default; the URL record and bot menu contract remain unchanged; failures remain visible without leaking keys.

**Non-goals:** Starting Funnel on this host, changing protected environment or installed systemd units, restarting services, managing Chrome, changing Mini App authentication, or guaranteeing public uptime.

## Decisions

1. Validate `MINIAPP_TUNNEL_PROVIDER` once at startup. Omitted means `cloudflare-quick`; invalid values fail clearly. `TAILSCALE_BIN` defaults to `tailscale` from PATH. Keep the existing Cloudflare command and five-second retry semantics.
2. Fetch `tailscale status --json` through the selected binary with bounded time/output; accept only a plausible node DNS name under `.ts.net`, stripping the final dot. Never log raw status JSON or arbitrary CLI lines.
3. Launch `tailscale funnel <MINIAPP_PORT>` without `--bg`, with stdin closed and combined output captured. Publish only after the output advertises `Available on the internet` and the expected node HTTPS URL. Bound startup wait; an enable URL, permission error, early exit or startup timeout does not publish. Classified failures get safe warnings and capped exponential retry (5–60 seconds). No automatic provider fallback.
4. Use the existing temp-file/replace publication shape, setting mode 0600 before replace. Remove stale state on Tailscale startup and on child exit/cancellation. Handle SIGTERM in the Python supervisor so unit stop can terminate its owned child and unlink the URL. The Cloudflare default keeps its existing URL detection and command.
5. Retain the bot's provider-neutral HTTPS validation and public scripts unchanged. Document one-time owner commands, public 443/8443/10000 versus local 8787, websocket support expected from HTTPS reverse proxy, rollback and the suggested installed unit description `Naghsheh Mini App HTTPS tunnel` (controller applies it).

## Risks / Trade-offs

- [Funnel not yet enabled] → Unit tests simulate readiness and denial; deployment/live HTTPS remains a controller smoke check. Do not claim a public probe passed.
- [CLI output changes] → Fail closed without publishing; bound startup and log a generic readiness failure. A future observed CLI version may justify a status/probe alternative.
- [DNS or certificate propagation delay] → The CLI serving signal is the publication gate; public reachability must be checked after controller setup. Stable DNS is not an uptime guarantee.
- [Unit stop timing] → SIGTERM cancellation cleans the URL and owned child; abrupt kill or host failure can leave a stale file until the next supervisor start, so startup removes stale Tailscale state.

## Migration Plan

Controller enables Tailscale HTTPS/Funnel and grants the local operator permission, adds `MINIAPP_TUNNEL_PROVIDER=tailscale-funnel` (and optional `TAILSCALE_BIN=/usr/bin/tailscale`) to the protected environment file, updates the installed unit description, then restarts only the tunnel unit and performs authenticated public smoke checks/menu verification. Roll back by restoring `MINIAPP_TUNNEL_PROVIDER=cloudflare-quick` and restarting only that unit. This change itself does not perform those steps.

## Open Questions

Whether Funnel is enabled and exactly how its first-run failure is worded on this tailnet cannot be verified without starting a public tunnel; the controller-owned live smoke check will record it.

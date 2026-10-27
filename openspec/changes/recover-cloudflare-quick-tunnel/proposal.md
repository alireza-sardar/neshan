## Why

A Cloudflare Quick Tunnel child can remain alive while its published hostname no
longer resolves. The current supervisor only reacts when the child exits, so a
dead hostname can leave the Mini App unreachable until an operator restarts the
tunnel service.

## What Changes

- Implement provider-neutral published-URL health checks and bounded
  Cloudflare child recovery without restarting the bot or Mini App service.
- Define atomic URL replacement, Telegram menu refresh, operator-only alerts,
  recovery event records and stale-link guidance.
- Retain Cloudflare Quick Tunnel as the selected free provider. Named Cloudflare
  Tunnel and Tailscale Funnel remain documented owner-only alternatives; neither
  provider migration nor credential handling is in this change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `deployment-operations`: Detect a failed public URL while its tunnel child
  remains alive, recover only that child under rate limits, and notify the
  owner without exposing sensitive tunnel data.

## Impact

This implementation affects `telegram_tunnel.py`, `telegram_app.py`, tunnel tests,
`telegram_bot.py` integration, operational documentation and the tunnel systemd
unit. It adds no provider setting, service restart, deployment, or credential
access.

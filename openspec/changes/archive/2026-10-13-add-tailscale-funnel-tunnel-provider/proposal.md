## Why

The Mini App currently depends on a Cloudflare Quick Tunnel whose hostname changes after restarts. The owner wants the existing tailnet node's stable public HTTPS hostname through Tailscale Funnel, while retaining Quick Tunnel as the default and rollback path.

## What Changes

- Add `MINIAPP_TUNNEL_PROVIDER=cloudflare-quick|tailscale-funnel` to the tunnel supervisor; the omitted value preserves current Cloudflare behavior.
- Supervise a foreground Tailscale Funnel, publish the node's HTTPS URL only after a serving signal, and remove the URL on exit. Report permission/enablement failures without exposing CLI output or silently changing providers.
- Document provider setup, operating limits, menu publication, the existing unit description correction, and rollback. Keep installed user units and protected environment files under controller ownership.
- Add isolated supervisor tests; no running service or operator browser is changed.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `deployment-operations`: HTTPS tunnel selection, stable URL publication, foreground lifecycle and provider-specific operational limits.

## Impact

`telegram_tunnel.py`, `docs/TELEGRAM_MINIAPP.md`, the README deployment pointer, focused tests, and the existing `deployment-operations` contract. `public-url.json` retains the existing `url` field and gains the existing `temporary` flag value `false` for Funnel. `telegram_bot.py` and public check scripts remain provider-neutral. There is no dependency upgrade, deployment or service restart in this change.

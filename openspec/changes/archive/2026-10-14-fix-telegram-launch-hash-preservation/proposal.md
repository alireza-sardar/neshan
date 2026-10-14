## Why

Boot readiness commit `6cb4c25` rewrote Telegram's launch fragment before the deferred SDK parsed it, causing every Telegram launch to become a guest. Controller hotfix `28b7aa2` is live; this follow-up records its contract and adds the signed-launch regression checks missing from preview verification.

## What Changes

- Specify preservation of opaque Telegram launch parameters before SDK initialization; retain the controller's existing runtime guard unchanged.
- Test actual shell rendering, pending tab interactions and retry with Telegram launch hashes.
- Add an isolated live signed-launch check using the existing authentication helper, without pre-seeding a session or exposing launch data.
- Audit later hash writers and make the signed live check a standard `agc-front` deploy verification step.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-tour-browser`: explicit pre-SDK launch-hash preservation and verification of the real authentication-to-unified-Tours flow.

## Impact

Tests, a bounded diagnostic script, `agc-front` guidance and canonical browser specs. No backend, auth bypass, runtime asset change, service restart, deployment or booking. The diagnostic uses only its own browser context on the existing loopback CDP lane and reports sanitized booleans/statuses/counts.

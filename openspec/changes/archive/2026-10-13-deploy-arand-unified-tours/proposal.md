## Why

The reviewed Arand crawler and unified Tours preview are ready, but the live catalog has no Arand rows and still uses an older search projection. Publishing the corrected hotel and room rates requires a coordinated catalog migration, service rollout, and recurring refresh so source evidence remains current.

## What Changes

- Merge the reviewed Arand unified Tours and hotel-rate work into main, retaining source-owned hotel groups, room rates, and separate airfare/visa charges.
- Add a production Arand enablement setting and a bounded Arand pass to the existing six-hour tour refresh, with per-agency failure reporting.
- Stage a backup and compatible `offer-search-6` catalog from fresh Arand source observations, then atomically install it with a guarded Telegram service restart and health checks.
- Document rollback and measured deployment evidence. Existing v1 Tours, Tahagasht quotes, and Maps jobs remain available.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `deployment-operations`: Refresh enabled agency sources independently and install a compatible catalog and reader with a guarded rollout.

## Impact

The Arand adapter, `scripts/refresh_telegram_tours.py`, deployment documentation, tests, the local catalog and Arand archive, and the `neshan-telegram` / `neshan-tour-refresh` user services. The public v2 response shape remains backward compatible; the projection interpretation advances from `offer-search-4` to `offer-search-6` together with its reader.

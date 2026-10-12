## Why

The owner has decided that Hipersia is not a suitable source for the active tour system. Its collector must no longer appear as an available agency or import new data, while the completed source evidence and implementation remain available for historical review.

## What Changes

- **BREAKING:** Retire Hipersia from the shared agency registry, CLI dispatch, and catalog import/quote provider creation.
- Stop the Hipersia-specific command entrypoints from starting new crawls or normalization; retain read-only archive status and integrity verification.
- Preserve the historical provider, fixtures, OpenSpec changes, diagnostics and private archives. Document the retired status and steps required for any future reactivation.
- Confirm the active shared catalog contains no Hipersia records; if that assumption fails, preserve them before removing active projections under a separate documented migration.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `hipersia-archive`: replace active provider registration with explicit historical retention and disabled collection/import behavior.

## Impact

Shared registry, Hipersia command entrypoints, their tests, usage documentation and capability index. Tahagasht and the Mini App remain unchanged. No source crawl, CDP visit, deployment or service restart is part of retirement.

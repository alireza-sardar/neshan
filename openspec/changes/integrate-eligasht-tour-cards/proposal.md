## Why

The shared Tours renderer needs to consume Eligasht's validated date, hotel,
room and flight evidence alongside the existing agencies. Phase 2 prepares the
production integration after the owner-approved preview, while keeping the
feature flag off until deployment approval.

## What Changes

- Port the production Eligasht adapter, registry metadata, projection and shared renderer changes onto the release branch.
- Rehearse against a read-only SQLite backup of the production catalog plus a private scheduled-refresh generation.
- Project Eligasht date × hotel × room × flight options, including linked prices and source freshness, without per-interaction agency requests.
- Preserve Alibaba's party calculator, price-kind labels, currency separation and existing shared-card behavior.
- Add a bounded CDP check for all six agencies, the major Eligasht and Alibaba flows, zero horizontal overflow and zero agency-origin requests during interaction.

## Capabilities

### New Capabilities

- `integrate-eligasht-tour-cards`: combine validated Eligasht cached options with the shared Tours card/detail preview.

### Modified Capabilities

- None. Existing canonical contracts remain unchanged; this is a preview integration over already-defined option-card and catalog contracts.

## Impact

The worktree-only changes affect the shared projection/renderer, Eligasht
integration tests and this change's evidence. No live service, main checkout,
worker_1 worktree or agency endpoint is modified. `ELIGASHT_TOURS_ENABLED` stays
off by default until the controller deploys it.

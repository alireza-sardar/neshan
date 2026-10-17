## Why

The owner approved Narvan publication on 2026-10-17 after qualification of 26 current offers, but its registration has no real search adapter. The private preview must preserve source geography, origin, booking and noncomparable prices rather than use the controller's scratch adapter.

## What Changes

- Add source-evidenced Narvan search facts, explicit capabilities and default-off `NARVAN_TOURS_ENABLED` registration.
- Add a registry-gated, bounded recurring refresh for the listed Narvan cohort so 24-hour listing evidence does not expire after rollout.
- Verify reviewed destinations through existing places/search APIs, adding narrowly evidenced places only where needed.
- Polish the generic UI: one Telegram capacity-confirmation line, consecutive route-summary deduplication with the full stop list retained, positive-result agency counts, and Persian text-query match labels.
- Stage a SQLite backup plus qualified bundles, rebuild the versioned projection, and verify an isolated real-data preview. Reviewed places change search facts, so writer and reader advance together from offer-search-7 to offer-search-8.
- Update agc-front integration guidance and provide a concrete deploy/rollback runbook. Keep this change active until controller deployment evidence.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `narvan-tour-crawler`: source-owned unified-search adapter and default-off enablement.
- `telegram-tour-browser`: generic booking, route and filtered agency-count presentation.

## Impact

Narvan search facts/registration and refresh, reviewed place data if justified, generic frontend, tests, private staging/verification tooling and skill documentation. No changes to search_v2.py or main's live assets; no production DB writes, merge, deploy, restart, booking or quote. Existing providers, source normalization, auth/boot and v1 remain unchanged.

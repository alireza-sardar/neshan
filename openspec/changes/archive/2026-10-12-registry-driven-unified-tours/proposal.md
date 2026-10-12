## Why

The unified Tours reader, projection and benchmark each enumerate Tahagasht and Dalahoo separately. Adding a third provider currently requires shared search code edits and can silently omit a registered agency.

## What Changes

- Make registry metadata the sole Tours agency directory: reviewed Persian name, enabled state, search adapter and display order.
- Derive projection refresh, v2 validation, search/meta/facets/warnings/version and benchmark coverage from the enabled registry entries. Keep disabled indexed rows stored but invisible.
- Give registered agencies with no usable projection an explicit warning while leaving other agencies queryable.
- Update onboarding guidance and verify with a test-only third agency. Keep v1, quote semantics, catalog facts, projection format and UI files unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agency-framework`: a registered Tours provider carries its integration metadata and requires no shared search-code edits.
- `tour-catalog`: projection refresh and visibility iterate enabled registry entries, isolating missing or failed agencies.
- `telegram-tour-browser`: v2 agency validation, metadata and search use the enabled registry set.

## Impact

`AgencySpec`, lightweight registry/adapters, `search_projection.py`, `search_v2.py`, benchmark, agc-front/agc-init guidance, tests and unified search documentation. No database migration or projection version bump is intended because stored facts and their interpretation remain unchanged.

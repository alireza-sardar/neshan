## Why
Tahagasht and Dalahoo expose different trip kinds and field semantics. The UI needs one fast, offer-owned search with explicit unknowns and agency filters.

## What Changes
- Add shared canonical places, reviewed agency mappings and normalized offer facts N1–N8 without changing legacy bundle or v1 interpretation.
- Atomically maintain an indexed flattened offer projection after bundle saves, with explicit backfill for existing catalogs.
- Add authenticated v2 meta, places, search and detail routes, deterministic relaxed/strict matching, contextual facets and version-bound cursors.
- Measure the real local catalog and verify representative source facts through operator CDP. Preserve quote endpoints, frontend and running services.

## Capabilities
### New Capabilities
None.
### Modified Capabilities
- `tour-normalization`: shared search facts and canonical places, explicit unknowns.
- `tour-catalog`: incremental search projection and versioned pagination.
- `telegram-tour-browser`: additive authenticated unified v2 endpoints.
- `tour-query-pricing`: comparable adult base rates and explainable matching.
- `agency-framework`: evidence capability manifests.

## Impact
Shared catalog/schema, agency-owned search projection rules, Telegram backend routing, new tests, offline index/benchmark tools and documentation. No new dependencies or frontend/deployment changes. Hipersia is excluded from v2.

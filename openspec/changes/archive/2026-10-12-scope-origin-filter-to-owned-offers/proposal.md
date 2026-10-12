## Why
Shared consumers match product-level alternative origins before selecting offers, so a Tehran query can return a Tabriz-owned offer. The Hipersia synthetic audit demonstrates this; the current Tahagasht catalog has no multi-origin eligible bundle, so its defect is latent.

## What Changes
- Filter each offer using its evidenced origin, falling back to product alternatives only when that offer has no identified origin.
- Scope returned origins, prices, price sorting and schedules to selected offers; keep current detail alternatives for other filters only within the requested origin.
- Preserve exact Mini App location matching, catalog matching semantics, current eligibility, currency math, source extraction and API shapes.

## Capabilities
### New Capabilities
None.
### Modified Capabilities
- `telegram-tour-browser`: offer-owned exact origins and coherent origin-specific results/facets/details.
- `tour-catalog`: origin-scoped search and offer access with associated schedules.
- `tour-query-pricing`: include origin in same-offer filtering.

## Impact
Shared Mini App and catalog query Python modules; separate regression/UI checks and evidence. No crawler/schema migration, production crawl, deploy, restart or Hipersia edits. Existing operator CDP verifies scoped public Tahagasht origin facts and isolated phone UI behavior.

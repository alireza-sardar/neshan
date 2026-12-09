## Why

Large dynamic-package inventories cannot be understood as thousands of flat hotel rows, while flattening them into one card must not destroy the source-owned date, hotel, room, transport and price relationships. The shared Tours UI needs a compact product card and a bounded progressive option browser that works for every agency without agency-specific frontend logic.

## What Changes

- Define a sellable-card identity: source products retain their identity, while an agency may explicitly group compatible dynamic package products by exact route and stay length.
- Keep every eligible offer indexed, apply search filters to one coherent offer, then aggregate card summaries from only the matching offers.
- Add an authenticated bounded options endpoint for departure-first or hotel-first exploration, contextual axis counts/minimum prices, sorted paginated hotel choices and exact offer summaries.
- Replace the provisional family selects with an RTL date strip, lazy hotel/rate list, reverse hotel-first path, selected-offer summary and sticky source CTA.
- Preserve selection in the URL hash and gracefully reduce single-value axes to facts.
- Add a generic, offline party-price calculator for dates that publish traveler-specific `PriceLine` rows, including source age, bed and occupancy labels, capacity bounds, mixed-currency totals and a fixed-party disabled state.
- Make every Mini App option, passenger and price interaction read only the periodically refreshed catalog/projection. The Mini App no longer initiates live agency quote traffic; it shows observation time and a public source link for confirmation.
- Precompute card summaries and contextual date/accommodation axes in a version-bumped projection so a 100,000-offer catalog searches in under 1 second and pages options in under 300 milliseconds.
- Update Alibaba package grouping to route + destination + nights while leaving its raw archive and bounded normalized products unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-tour-browser`: search cards become compact product aggregates and detail gains a generic progressive option browser and authenticated lazy options API.
- `tour-catalog`: the versioned offer projection retains an explicit card identity and supports bounded relationship queries without loading all bundle JSON.

## Impact

This changes the v2 search projection version, response summaries, detail/options routes, both Mini App Tours renderers, Alibaba package family and traveler-rate metadata, tests, preview checks and integration documentation. Source archives, the legacy authenticated quote API contract, authentication and the default-off Alibaba rollout remain unchanged, but the Mini App no longer invokes that quote contract. An explicit private projection rebuild is required before preview or deployment.

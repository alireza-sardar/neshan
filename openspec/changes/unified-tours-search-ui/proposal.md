## Why

The current Tours tab presents Tahagasht-only product cards and cannot explain offer-level matches across agencies. The backend is defining unified v2 search; the owner needs a mobile-first, reviewable preview before any live app change.

## What Changes

- Build an isolated multi-agency Tours frontend with destination autocomplete, agency and trip-kind filters, advanced facets, explainable offer cards, details, pagination and honest unknown/error states.
- Add a small mock/real v2 data adapter and sanitized contract-shaped fixtures derived from current eligible catalog bundles.
- Add an isolated local preview route and frontend tests. Preserve the Maps shell and existing backend/quote routes; do not deploy, merge or alter the served main checkout.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-tour-browser`: additive preview behavior for unified v2 offer search and detail presentation.

## Impact

Only worktree frontend assets, mock-fixture generation, frontend tests and this OpenSpec change. The v2 backend contract is owned by `unified-offer-search-v2`; no backend or deployed service changes are included.

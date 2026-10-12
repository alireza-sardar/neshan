## Why

The unified Tours destination picker publishes Latin text as `name_fa` for 17 unreviewed province records. It also shows some same-name provinces beside cities with the exact same current offer set, including Istanbul twice with count 255. These choices are confusing and violate the Persian display contract.

## What Changes

- Publish only places with a reviewed Persian display label in v2 `/places` and place facets; retain their IDs and aliases internally for exact matching.
- Suppress a province choice when a city in the same country has the same canonical name and the identical set of eligible destination offers. Keep both when their offer sets differ.
- Add registry-wide and endpoint regressions, a dated before/after audit, and the display rule to the unified Tours contract.
- Preserve offer facts, exact destination filter IDs, zero-count useful options, v1 behavior and the current projection interpretation. No projection backfill is needed for this reader-only presentation change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-tour-browser`: clarify Persian place presentation and same-name province/city deduplication in the additive v2 search API.

## Impact

`travel_crawlers/search_v2.py`, v2 contract tests, `docs/UNIFIED_TOURS_SEARCH.md`, and the `telegram-tour-browser` spec. No crawler, gazetteer, stored projection, data migration, frontend asset or service restart changes.

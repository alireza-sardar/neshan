## Why

The current v2 `best` tie-break rewards exact IRR prices even when the visitor did not request a price constraint. On the 2026-10-12 current catalog, all first 20 default results are Dalahoo although Tahagasht has most eligible offers. Repeated short titles also crowd out distinct trips.

## What Changes

- Rank only active filter matches, with exact-price preference only for price-constrained best searches.
- Interleave enabled agencies deterministically among equal-relevance offers using bounded proportional fairness, while prioritizing nearer evidenced departures and fresh listings within each agency.
- Spread repeated same-agency titles across results without merging distinct source executions; expose a backward-compatible same-title count.
- Preserve explicit sort semantics, offer-level facts, v1 routes and version-bound cursor behavior.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `tour-query-pricing`: define fair, date-aware and explainable v2 best ordering and title diversity.

## Impact

`travel_crawlers/search_v2.py`, `docs/UNIFIED_TOURS_SEARCH.md`, focused v2 ranking tests and benchmark evidence. Stored projection facts and `offer-search-4` remain unchanged; no catalog rebuild, crawler, UI, quote or service deployment is part of this change.

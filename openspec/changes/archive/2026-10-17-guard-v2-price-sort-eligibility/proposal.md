## Why

The live Istanbul price sort was reported to lead with unpriced quotes despite 87 priced rows in the projection. A read-only audit of the shared catalog found that those 87 rows are historical, unqualified rows with no current listing check; all 255 eligible Istanbul rows are unpriced. We must preserve the current-offer gate while making the intended price ordering explicit and regression-tested.

## What Changes

- State explicitly that, within the same active-filter match tier, eligible offers with comparable IRR prices precede eligible unpriced offers under either price sort.
- Make the existing null-last SQL ordering explicit and add regression cases for price ascending/descending, departure and duration sorts, strict/relaxed modes, cursor paging, and stored-but-ineligible priced rows.
- Record the live catalog qualification audit. No archived offer becomes current, no pricing or API payload semantics change, and no projection rebuild is required.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `tour-query-pricing`: clarify explicit price-sort order within an eligibility and match tier, retaining all existing matching and sorting scenarios.

## Impact

`travel_crawlers/search_v2.py`, the unified v2 search tests, and the canonical tour-query-pricing requirement after archive. The SQL refactor is order-equivalent for eligible offers; the projection schema/version and API contract remain unchanged. No service restart or catalog write is performed in this change.

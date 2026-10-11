## Why

Mixed Persian/English hotel descriptions, lists and numeric expressions reorder in the RTL app. Price tables do not sufficiently explain that each offer belongs to a particular hotel and its rows represent traveler/room conditions; unbound category advertisements look like extra hotel prices.

## What Changes

- Direction-isolate Latin phrases and numeric expressions in safe rendered app text, with RTL list markers/alignment and preserved source text/order.
- Label every price option with its evidenced hotel/stays, meal plan and nights; explain occupancy, bed/age rules and charge basis per row.
- Clearly distinguish hotel-bound rates from unbound advertised starting prices, retain original rate text in an expandable source section and explain unknown amounts without inventing them.
- Add an inspectable database view joining offers, price rows and ordered hotel stays; audit existing associations without rewriting source values.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-tour-browser`: mixed-text fidelity and understandable hotel/room price context.
- `telegram-results`: mixed Persian/English/numeric text in shared app rendering.
- `tour-catalog`: queryable offer/rate/accommodation context with explicit unbound status.

## Impact

Shared app text helper, tour rendering/styles, additive SQLite view, focused database/browser checks and usage documentation. Preserve source names, prices, original labels, availability/filter semantics, routes, hotel stars, date provenance, safe HTML, private data and Maps quotas. Publish static files and apply additive database DDL without service restart or full reimport.

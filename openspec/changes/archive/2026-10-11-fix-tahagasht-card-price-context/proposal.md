## Why

The owner's attached-CDP audit confirmed all ten Kusadasi hotel mappings and fifty published rate rows. It also found that category cards express toman through an icon, which the extractor omitted, making three repetitions of the same starting-price advertisement ambiguous.

## What Changes

- Retain explicit currency-icon evidence and starting-price labels in category price observations.
- Normalize evidenced units without guessing missing hotel/traveler context, and explain category advertisements and their actual category source in the app.
- Correct the three saved Kusadasi observations through evidence-backed targeted re-normalization, preserving source history, other tours, availability and original price amounts.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `tahagasht-archive`: explicit semantic price-unit capture in listing cards.
- `tour-normalization`: evidenced card money units and starting-price context.
- `telegram-tour-browser`: category advertisement label and category provenance without invented hotel association.

## Impact

Tahagasht category/DOM extraction, normalization, catalog repair for one audited product, and price-panel rendering/tests/docs. Additive observation fields; no dependency or API break. Preserve decimal conversion, unknown/zero fidelity, independent availability, same-offer filters, ordered routes, immutable history, operator Chrome and current user jobs.

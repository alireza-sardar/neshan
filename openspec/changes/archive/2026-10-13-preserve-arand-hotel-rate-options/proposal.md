## Why

The Arand preview loses the ownership of hotel and room rates in source tables. Tour 9203 advertises a 5-star hotel group and an ECO hotel group with different room prices, but the preview displays generic city hotels and treats an approximate airfare as part of one starting price. This gives readers incorrect accommodation and price meaning.

## What Changes

- Capture Arand's structured price/accommodation groups and their room categories, explicit unavailable categories, named hotels, cities, nights and separately stated airfare or visa costs from the public detail DOM.
- Normalize each evidenced group as an offer with its own accommodation option and room rate lines. Unknown group facts remain unknown; no group inherits another group's hotels or nights.
- Make the shared detail UI display the selected offer's hotels, room rates and additional costs with clear currency/basis labels. This is a generic contract/UI correction, with no agency-specific rendering branch.
- Recapture and re-normalize a bounded set of affected foreign executions in the private Arand preview catalog, then rebuild its projection and verify the result visually. The deployed service and shared catalog remain untouched.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `arand-tour-crawler`: Preserve source price-group ownership, exact room-rate meaning, hotel identities and excluded cost meaning in normalized offers.
- `telegram-tour-browser`: Display only the selected offer's accommodation/rates in detail, keeping alternative groups distinct.

## Impact

Arand source extraction and normalization, versioned archive/projection facts, the shared v2 detail payload and common Tours detail rendering, source-shaped fixtures and tests, and the isolated preview catalog. Existing v1 routes, production service and source booking path are preserved.

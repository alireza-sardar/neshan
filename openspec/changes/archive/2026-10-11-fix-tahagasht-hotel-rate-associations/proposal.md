## Why

The app merges hotel-specific rates into unassociated prices for published multi-city hotel combinations. On the Phuket/Pattaya seven-night detail page, the source has 14 distinct accommodation cards but normalization creates only the first hotel from each card and cannot match its combined hotel-name price context.

## What Changes

- Capture each published price-card boundary and every hotel member's own name, city, stars, meals and source evidence.
- Normalize a price-card combination as one accommodation option with ordered hotel stays; bind its traveler prices by source card identity, including repeated hotel names across alternatives.
- Re-extract affected archived pages offline and reproject catalog bundles while preserving immutable captures, checkpoints and current eligibility.
- Verify the source DOM and app UI, and render all hotels for each price table with their evidenced context.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- tour-normalization: preserve source-published accommodation combinations and rate associations.
- tahagasht-archive: capture hotel-group/rate provenance in derived detail entities.
- telegram-tour-browser: display each price option's complete hotel combination and stay context.

## Impact

Tahagasht HTTP/compatibility extractors, derived entity and normalizer versions, normalized catalog and existing tour detail UI as needed. Shared ABC/quote flow, freshness and exact itinerary policy remain. Required source observation uses existing known-profile CDP; production recurring extraction stays offline/HTTP with bounded resources. No full-date inventory scan or booking.

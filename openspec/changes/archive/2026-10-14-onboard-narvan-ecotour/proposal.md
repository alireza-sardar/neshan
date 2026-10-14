## Why

Narvan Ecotour publishes dated domestic group tours with source-owned route, transport, accommodation and price facts. Its domestic product pages also expose WooCommerce stock state. A provider can preserve these facts in the shared catalog while excluding sold-out, stale, ambiguous and unreviewed departures. The inspected cart calls its quantity `تعداد محصول` without saying how many travelers the price covers, so the current Tours quality gate withholds publication pending source evidence. International editorial tour pages use a different commercial flow and require separate qualification.

## What Changes

- Add a bounded Narvan Ecotour provider using the shared `BaseTravelCrawler` orchestration and a separate source archive.
- Discover the two aggregate tour listings, paginated WooCommerce tour categories and declared sitemap graph, retaining their distinct provenance; keep currently unqualified offers noncurrent rather than guessing their price basis or booking status.
- Extract source-owned departure, ordered itinerary, transport, accommodation, price and stock facts without inventing absent hotel names or international airfare totals.
- Register the provider as a crawler; leave unified Tours enablement for the `$agc-front` handoff after validated bundles and offer coverage are reviewed.

## Capabilities

### New Capabilities

- `narvan-tour-crawler`: Narvan listing/sitemap discovery, public detail extraction, current-offer qualification, normalized bundles and bounded refresh.

### Modified Capabilities

None. The shared agency, normalization, current availability and catalog contracts are preserved.

## Impact

New files under `travel_crawlers/agencies/narvan/`, its registry entry, source fixtures/tests and a source audit. No deployed service, existing agency, schema or Mini App UI changes are intended.

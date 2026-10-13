## Why

Arand Tour is a Tehran agency whose public fixed-departure pages expose useful source-owned tour facts and booking states. The shared catalog has no Arand provider, so its eligible offers cannot be collected or normalized reproducibly.

## What Changes

- Audit Arand's primary listing families, sitemap graph, representative detail and booking templates through the operator browser and bounded public HTTP.
- Add an Arand `BaseTravelCrawler` provider with separate raw archive, resumable discovery/qualification, source-specific current-offer decisions, and validated normalized bundles.
- Exclude historical, sold-out, unsupported flexible and semantically unresolved candidates from current publication while retaining diagnostic evidence. Preserve source-owned mixed-currency starting quotes as explicitly partial `from` prices for otherwise qualified fixed departures, without inventing a complete comparable IRR fare.
- Add source fixtures, contract and lifecycle tests, and a measured bounded collection run. Unified Tours UI publication is a separate `$agc-front` handoff.

## Capabilities

### New Capabilities

- `arand-tour-crawler`: Arand discovery, source qualification, normalization and bounded collection.

### Modified Capabilities

None. The shared agency and Tours contracts remain unchanged.

## Impact

New code under `travel_crawlers/agencies/arand/`, registry entry, source tests and fixtures, agency audit documentation, and separate Arand archive/checkpoints. No deployment or shared-catalog write is required for implementation verification.

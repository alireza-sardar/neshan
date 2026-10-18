## Why

Eligasht's public tour search has source-owned route/date, flight, hotel-room,
price and stock data that can provide a bounded live Packages scope.

## What Changes

- Add an Eligasht `BaseTravelCrawler` with a private resumable archive, paced
  anonymous API collection and zero-network offline normalization.
- Cover source-published route/date/night windows during the next 30 days,
  preserving route/flight/hotel/room ownership and rejecting incomplete,
  sold-out or nonsensical rows with explicit reasons.
- Register an off-by-default unified-Tours adapter and refresh hook, then stage
  a private unified UI preview only.
- Make periodic collection the sole source interaction boundary: Mini App
  searches, option choices and displayed rates use only normalized cached data,
  while cards disclose the observed time and a public source-confirmation link.

## Impact

New `eligasht` agency package, registry entry, refresh wiring and source
fixtures. `ELIGASHT_TOURS_ENABLED` remains off by default. No production
catalog, deployment, service or UI rollout is in scope.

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
fixtures. `ELIGASHT_TOURS_ENABLED` remains off by default. Production readiness
adds a registry-gated four-shard periodic refresh and a copy-only rehearsal;
it does not import to the live catalog, change service configuration, restart,
or deploy.


## Audit correction

Extend the cached periodic collection to capture source-owned room choices and
complete selected-flight facts. Make refresh generations atomic and retry only
safe transient HTTP failures within the existing resource budget. Cached
two-adult package totals remain fixed-party facts; no user-time source calls or
traveller-rate extrapolation are permitted.

## Raw retention and flight-options correction

Retain two complete raw search generations per window and cache room and
flight-alternative responses as bounded, additive layers.  A failed enrichment
must never remove a valid base offer.  The periodic collector remains the only
Eligasht network client; the Mini App reads cached options only.

## Flight-delta corrective scope (2026-10-19)

Correct cached Eligasht `search-flights` interpretation: its `totalPrice` is a
signed change from the selected flight, not a hotel package total. Preserve
only source-evidenced package totals and prevent relative flight deltas from
entering price search/ranking.

## Context

The indexed v2 reader and UI are integrating against a shared SQLite catalog. Current projection `offer-search-3` has 818 qualified Tahagasht rows with null date kind. An Istanbul product repeats the same dated-search item key across category cards. Its repeated offers have no distinct variant, hotel, transport or price fact. The source uses a default flight graphic and airline logos as images on many cards.

## Goals / Non-Goals

**Goals:** Make the v2 contract complete and truthfully displayable. Preserve offer ownership, date evidence, v1 behavior and bounded indexed reads.

**Non-Goals:** Change source crawling, live quote pricing or frontend rendering.

## Decisions

1. Parent lookup uses null-safe country code. Facet option universes use reviewed canonical place IDs and finite contract enum values, plus observed meal plans and star values. Counts remain contextual and zero-capable. Unknown free-text meal plans have no invented complete registry.
2. Date kinds are always explicit. Owned schedules take priority. A product-wide flexible schedule applies to an unscoped offer only when all nonexcluded product departures are of the same `user_selected`/`on_request` flexible kind; otherwise the offer is `unknown`. Start/end remain null when unproven. This does not grant fixed-date ownership from a sibling offer.
3. Detail groups Tahagasht cards only if they share a nonempty source `item_key` and the public semantic offer fields are equal after excluding surrogate IDs. It exposes one representative `offer_id` and the full `offer_ids` list. Distinct prices, origin, dates, hotels, transport, availability or quote controls prevent grouping. Requested duplicate IDs select the representative. Raw catalog offers remain separate for audit and v1. Search rows remain separate in this change; this contract only addresses detail choices.
4. `image.generic=true` is derived from reviewed default-flight asset, default-airline alt or source airline-logo path. Other accepted images carry `generic=false`. No generic inference from repetition alone because valid destination photos can be shared.
5. Projection facts change to version `offer-search-4`. The version constant, reader check and typed 503 response ship in one commit. `ProjectionRebuildNeeded` distinguishes a missing/incompatible index from ordinary I/O errors; response has `code=projection_rebuild_needed`, `rebuild_needed=true`, no private path or catalog details. Build on a disposable catalog copy before committing. Rebuild the shared projection only after committing compatible code. Old reader versions already fail closed on mismatch with generic 503; deployment must deploy reader and run the documented rebuild together before enabling v2.
6. V2 detail keeps existing per-offer `quote_inputs` controls. No second v1 request or altered quote request is needed; prove it in tests and docs.

## Risks / Trade-offs

- Full canonical geography options enlarge meta responses; bound the registry, SQL query time, serialized cache and benchmark latency.
- Source cards with the same key can still differ; semantic equality blocks unsafe merging.
- A projection version mismatch interrupts v2 until explicit streamed rebuild; v1 remains available and the default flag keeps v2 off during rollout.
- Operator CDP observation is required for Tahagasht source interpretation; use one owned page, bounded public capture, no operator tab closure or raw private diagnostic retention.

## Migration Plan

Commit reader, projection, docs and tests together. The isolated catalog copy proves the rebuild without changing the shared database used by the old process. The controller deploys the matching reader and runs `.venv/bin/python scripts/rebuild_tour_search.py --catalog var/travel-catalog/catalog.sqlite3` as one release operation; it checks status and v2 endpoints before enabling the existing rollout flag. Rollback requires the prior code and rebuilding its matching projection, or leaving v2 disabled.

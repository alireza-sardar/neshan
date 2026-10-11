## Context

2026-10-11 inventory: 20 current unbound detail offers (100 traveler rows) and 538 category advertisements across 205 current products. All 20 detail URLs were independently visited in the existing known-profile CDP session and fetched anonymously with one pooled HTTP worker. Every page has one `.pricesBoxes` table and one `#tourHotels` section labelled «هتل‌های محل اقامت», with one to five named hotel blocks; no hotel-price alternative cards. Python HTTP and rendered DOM hotel/price facts match; all 100 stored raw price rows match the live source after ignoring extraction-added decimal/unit fields. This is an association defect, not stale detail amounts.

## Goals / Non-Goals

**Goals:** Carry explicit fixed package scope into raw entities and normalized accommodation/rates; audit preserved advertisements and remaining unknowns; clarify app display; repair saved data.

**Non-Goals:** No inferred hotel city/star/meal/night fields from free descriptions or neighboring data, no confirmed inventory or new quotation semantics, no archive history deletion or operator-browser restart.

## Decisions

- Recognize fixed scope only within `#tourCaptureRoot`: exactly one `#tourHotels` section with the observed accommodation heading, named complete `.pi-content` membership, exactly one `.pricesBoxes` owning every price row, no alternative hotel-price cards, and no alternative-choice wording in hotel headings. Scope marker, group ordinal and expected member cardinality belong to captured HTML/version. Generic hotel introductions without this contract stay unbound.
- Give each hotel member the same package group ordinal and scope marker, and each rate component the matching group ordinal. Validate complete expected membership before normalizing; use one fixed accommodation option with source member order, individual unknowns retained. These section-level ordinals never become cross-refresh hotel identifiers.
- Preserve existing price-card and category contracts; all category rates stay advertisements unless their own source explicitly associates a hotel/traveler basis. UI heading distinguishes category advertisements from unresolved detail rates using the existing public category provenance wording and absent traveler rows; internal quality flags remain private. Category explanation retains unknown hotel/room and provenance.
- Version extraction/normalization and replay tour details offline one at a time. Use shared ABC orchestration/checkpoints to write catalog projections and immutable versions. No source refetch necessary for matching detail facts. Do not assign stale observation times a new current time through offline replay.
- Source audit: one owned CDP tab, existing lane, public semantic captures; direct HTTP budget 20 detail requests, concurrency one, existing streamed 8 MB cap and pacing/timeouts. Further advertisement audit uses the same client with at most 190 source-page GETs, retains only relevant cards per iteration and persists diagnostic results incrementally. No booking/search POSTs needed for static rates.

## Risks / Trade-offs

- Section heading alone could describe alternative suggestions → require single package table, observed root, complete names, reject alternative heading wording, preserve unknowns on ambiguity; regression checks missing members and multiple tables.
- Published hotel order is not always chronological → keep group source order without deriving itinerary order; existing explicit route contract remains.
- Source amounts may contain typos → preserve displayed units/values without correcting them; published rates still require agency confirmation.
- Shared deployed database/timer could write concurrently → scoped idempotent versioned replay, SQLite transactions and existing writer isolation; preserve unrelated provider work.

## Migration Plan

Bump entity version and normalizer version; selectively re-extract detail pages, replay shared provider, verify raw-to-normalized relations/values, integrity and authenticated app. Raw source versions allow rollback via previous extractor/normalizer; app catalog/WAL invalidation exposes saved repairs without restart. Record measured wall/CPU/VmHWM with Chrome memory excluded.

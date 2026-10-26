## Context

Eligasht's provider streams raw search pages into its private archive, but a
finished 1,424-hotel Istanbul window remains one logical
`NormalizedTourBundle`. A clean-process profile measured 58 MiB at startup,
91 MiB after provider normalization, 143 MiB after
`BaseTravelCrawler.validate()`, and 272 MiB VmHWM after
`TourCatalog.save_bundle()`. The last stage validates, serializes and writes a
second full model copy. Collection itself stayed near 74 MiB RSS; this is a
shared catalog persistence boundary, not a source transport issue.

## Goals / Non-Goals

**Goals:**

- Bound catalog write memory for large products without weakening Pydantic
  validation or publishing partial package relations.
- Retain one logical product identity and its source-owned offer, hotel, room,
  flight, price and departure associations.
- Permit a later refresh with fewer chunks to retire stale chunk rows only when
  the complete replacement commits.

**Non-Goals:**

- Change crawler extraction, source archives, search ranking, API contracts or
  the Mini App.
- Publish an incomplete capture, bypass validation, or implement this proposal
  in the present change.

## Decisions

1. **Stage validated chunks in one SQLite transaction.** The base crawler will
   divide a source bundle into deterministic entity chunks after whole-bundle
   structural validation. Each chunk carries the stable tour id, content hash,
   ordinal and membership manifest. The writer accepts each bounded chunk and
   tracks the expected count; public rows remain invisible until all expected
   chunks validate and the manifest commits.

2. **Retain atomic replacement semantics.** A commit swaps the prior product
   membership only after every replacement chunk is present and validated. A
   failure rolls back the staged set and leaves the prior complete version
   readable. This preserves `save_bundle()`'s all-or-nothing contract.

3. **Avoid duplicate model cloning.** The catalog accepts a trusted,
   already-whole-bundle-validated streaming representation from the base
   orchestrator and rechecks per-chunk invariants. It does not call
   `model_dump()` plus a second full `model_validate()` for every product.
   External callers retain the existing `save_bundle()` behavior until migrated.

4. **Chunk only at association-safe boundaries.** Offer-owned accommodation,
   transport, price lines, departures and source evidence remain in the same
   chunk. Product-level facts are repeated or staged as immutable headers;
   the final manifest verifies all foreign references before publication.

## Risks / Trade-offs

- **Partial staged data or crash** → SQLite transaction and manifest state
  prevent it from becoming visible; startup cleanup removes abandoned stages.
- **Chunk boundary relationship loss** → deterministic membership and
  foreign-reference validation reject the batch before swap.
- **Migration interruption** → preserve existing tables/version until staged
  migration completes; rollback leaves the old reader and data intact.
- **Memory reduction below target is not guaranteed** → benchmark the same
  Istanbul workload before/after; adjust bounded chunk size only from measured
  results.

## Migration Plan

1. Add staged-batch tables and feature-gated writer/reader support.
2. Write existing bundles through the legacy path while tests exercise both
   paths against a private catalog copy.
3. Enable batch persistence, rebuild private projections and compare catalog
   content/search results byte-for-byte where ordering permits.
4. Roll back by disabling the batch writer; prior complete bundle versions
   remain canonical. Do not delete staged state until recovery succeeds.

## Open Questions

- What chunk size meets the 100–150 MiB target across the largest observed
  window without increasing SQLite transaction time unacceptably?
- Can the validation boundary accept a typed iterator without materializing a
  full model, or must a compact validated manifest be added to the domain?
- Does search projection rebuild require an explicit version bump after the
  storage-only migration?

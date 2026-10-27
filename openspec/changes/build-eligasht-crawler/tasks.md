## 1. Source contract
- [x] 1.1 Re-observe public search, pagination, price/guarantee, stock and booking-entry states in parked CDP context. (Completed: search-key polling and page count observed; no second calendar/flight endpoint observed.)
- [x] 1.2 Implement bounded source discovery, archive, extraction, normalization and current classifier. (Implemented source-search 30-day × 3--7-night shards; live cohort verification pending.)
- [x] 1.3 Add source-shaped fixtures and zero-network offline normalization tests.

## 2. Shared integration
- [ ] 2.1 Register the off-by-default provider, search facts and main-compatible gated scheduled refresh.
- [x] 2.2 Stage a private catalog and verify API/UI in light and dark owned CDP contexts. (Fixture-only preview completed; real source cohort pending.)

## 3. Verification and handoff
- [x] 3.1 Run focused tests, baseline, bounded live crawl and measurements. (Tests passed; bounded live crawl blocked on source manifest.)
- [x] 3.2 Strictly validate OpenSpec and retain this change active for preview approval. (Owner approved preview 2026-10-27.)

## 4. Availability correction
- [x] 4.1 Re-observe room selection and sold-out signals in a parked owned browser page. (Observed enabled CTA and selection state for a zero-count source card; operator tabs preserved.)
- [x] 4.2 Correct zero-count availability handling and add fixtures/tests; stream each API page to the archive during collection.

## 5. Cached interaction contract
- [x] 5.1 Retain source-returned price rows, capacity and selected-flight seats in normalized cached facts with their observation time.
- [x] 5.2 Expose cached observation and confirmation-link facts generically in v2 results and verify that user interaction performs no agency request.


## 6. Independent audit corrections
- [x] 6.1 Re-observe room and desktop flight-alternative source calls through an owned parked CDP context.
- [x] 6.2 Capture room alternatives, detailed selected-flight facts, fixed-party pricing and CTA provenance in cached normalized bundles.
- [x] 6.3 Make page generations atomic/resumable and add bounded transient retry/backoff with attempt evidence.
- [x] 6.4 Add source fixtures, rerun a bounded shard plus offline normalization, and report option/funnel/resource measurements.

## 7. Nonblocking room enrichment review
- [x] 7.1 Promote validated base search generations independently of room enrichment.
- [x] 7.2 Add rotating additive room cache/cursors and fallback display facts.
- [x] 7.3 Retain active plus previous complete raw page generations; cache bounded rotating flight alternatives and measure a shard-0 recapture plus offline normalization. (Measured; the ~100 MiB normalizer target remains unmet and is recorded in design.)


## 8. Base-first budget and memory regression
- [x] 8.1 Reserve Phase A for every due search window and pages before any additive room or flight expansion; record phase metrics.
- [x] 8.2 Remove all-page enrichment materialization and profile one large window; documented the remaining shared validation/persistence memory boundary and smallest safe follow-up.
- [x] 8.3 Run a fresh shard-0 capture and offline normalize; recorded coverage, offer funnel and phase metrics. The catalog persistence memory target remains a documented shared-contract follow-up.

## 9. Flight alternatives and transport retry regressions
- [x] 9.1 Normalize cached source flight alternatives into transport-specific, price-linked offers while preserving the selected default pair.
- [x] 9.2 Add fixture coverage for alternative ownership/pricing and 429, 503, timeout and invalid-JSON transport behavior.
- [x] 9.3 Re-normalize the private run-8 archive offline and record normalized alternative counts; focused/baseline checks completed.

## 10. Flight-delta pricing correction
- [x] 10.1 Re-observe Istanbul and Kish desktop chooser rows and baseline package-price semantics in an owned parked CDP context.
- [x] 10.2 Normalize a cached alternative as a package offer only from an evidenced selected-pair baseline plus signed source delta; retain otherwise-unpriced alternatives as transport facts.
- [x] 10.3 Add regression fixtures for signed deltas, absent baselines, and family package minima; re-normalize run-8 offline and measure counts.

## 11. Production-readiness rehearsal
- [ ] 11.1 Merge current shared refresh/catalog/registry behavior and wire registry-gated UTC four-shard Eligasht refresh with independent partial-success status.
- [ ] 11.2 Record hard collection/catalog-memory bounds and run a scheduled-equivalent copy-only rehearsal against a production SQLite backup.
- [ ] 11.3 Run focused and full verification, strict validation, and retain the change active for phase-2 card integration and deployment approval.

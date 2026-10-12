## Context

`UnifiedTours._search` currently sorts equal `best` matches by comparable exact price before freshness. The current read-only catalog has 852 Tahagasht and 113 Dalahoo eligible offers; a no-filter first page has 20 Dalahoo cards. Dalahoo executions also reuse short titles for distinct programs, so merging solely on title would lose facts.

## Goals / Non-Goals

Goals: deterministic agency exposure among equal-relevance offers, date relevance when requested, varied titles near the top, stable cursors, and sub-500 ms search p95 on the shared catalog. Preserve explicit sort, filters, price math, projection facts and v1 behavior. No source crawl, UI edit, shared-catalog write or service restart.

## Decisions

1. **Relevance tier.** Count only active predicates returned by `predicates()`. For a date-range filter, use its evidenced match as the next tier so an on-request/unknown date cannot outrank a fixed range match at equal total score. Only when a price bound is set does an exact comparable base price become a further `best` tier. Explicit `price_asc`, `price_desc`, `departure` and `duration` retain their current SQL order.
2. **Fairness.** Within each relevance tier, compute each agency's eligible row count `n`, the smallest nonempty agency count `n_min`, and its one-based local ordinal `k`. The fairness key is `(k - 0.5) / min(3, sqrt(n / n_min))`, ascending. This square-root proportional schedule gives larger agencies more slots but caps their weight at 3:1 relative to the smallest agency in that tier. Exact equal keys resolve by registry display order then agency slug and stable result ID. Every agency enters as a dynamic registry member; no slug list is hard coded. The SQL window query computes ordinals/counts from indexed scalar rows and only deserializes one result page in Python.
3. **Local relevance and title diversity.** Within an agency/tier, rank the first matching card of each normalized short title ahead of later cards with that title; then use nearest eligible fixed/window departure, fresh listing time and stable result ID. Do not group or collapse distinct source tours, dates, prices or programs. Return `same_title_count` and `same_title_position` as optional additive card fields, scoped to matching offers of one agency. The UI's current agency+tour grouping remains unchanged and can ignore these fields.
4. **Cursor compatibility.** The ranking algorithm marker is included in the reader's `catalog_version` hash, so a pre-change cursor returns the existing 409 refresh response after release. The stored `offer-search-4` projection format and writer stay unchanged; no rebuild is required.

## Risks / Trade-offs

- Window ranking scans eligible scalar rows for `best`; measure cold/warm p95 and process RSS. The request still has a two-second SQLite progress deadline and 50-row output bound. Existing facets dominate some queries and remain cached by catalog version.
- Short-title diversity can defer genuinely different programs bearing one title. They remain separate, included in `total`, reachable via paging, and identifiable by `same_title_position`; it never asserts equivalence or merges their price/date facts.
- SQLite math functions vary by build. Register the small deterministic fairness function on the read-only connection rather than relying on SQLite's optional `sqrt()`.

## Migration Plan

Deploy only after controller approval. Reader code and docs ship in one commit, with no schema or projection rebuild. Old cursors get 409 and the UI refreshes search. Rollback to the prior reader restores its ordering; the same `offer-search-4` catalog remains readable. Keep the v2 flag off until the ranking release is approved and smoke-tested.

## Open Questions

None for this bounded change. Long-term learned relevance or source-series identity requires a separate evidence-backed contract.

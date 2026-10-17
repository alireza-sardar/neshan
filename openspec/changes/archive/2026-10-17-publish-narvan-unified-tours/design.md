## Context

Narvan has 26 qualified bundles in a private catalog, while its registry entry is disabled and lacks a search adapter. The controller's scratch preview deliberately omitted geography and cannot be published. The main checkout serves live assets; this change is confined to the `narvan-front` worktree until review.

## Goals / Non-Goals

**Goals:** Map only source-owned Narvan facts into the shared offer projection; enable via a default-off environment flag; resolve reviewed Persian destinations; make three generic card presentation corrections; prove an isolated staged preview.

**Non-Goals:** Recrawl or requaliﬁy source offers, change booking/quote semantics, fabricate per-person prices, modify `search_v2.py`, deploy, or mutate the shared catalog.

## Decisions

1. **Agency-owned adapter.** Add `search_facts.py` with the standard `FILTERS`, origin, region, trip-kind and base-line hooks. Use explicit product and raw-source narrative/fact fields with provenance. Exact map-place province phrases and exact international country names in source titles may resolve. Unresolved/ambiguous text stays unresolved. Do not infer destinations from flight connections. Only a source-priced cart rate with `per_person` charge basis is comparable; Telegram-registration prices with unknown basis remain indicative.
2. **Registration.** The Narvan `AgencySpec` gains a lazy search-adapter path and a `NARVAN_TOURS_ENABLED=1` gate, default off. The registry and frontend remain agency-neutral. No network or DB work occurs on registry import.
3. **Reviewed places.** Add only source-evidenced Khalkhal and Kalardasht city names/aliases with provenance. An unreviewed province is omitted. Because this changes projected place resolution, increment `search_projection.VERSION` from offer-search-7 to offer-search-8 in the same commit as its reader, then rebuild offline. Old projections return the existing 503 rebuild-needed response.
4. **Generic rendering.** A registration confirmation line owns the capacity message; suppress an identical availability badge on that card. Compact route text collapses adjacent equal display names, while expanded route nodes and source facts keep every stop. Agency count derives from positive `agency_counts` in the current response, not meta registrations.
5. **Private proof.** Back up the production catalog using SQLite backup to `var/health/narvan-front/`, import only validated qualification bundles into that copy, rebuild there with Narvan enabled, and run the existing loopback preview on port 8796. Source observation uses one owned CDP context/tab in operator Chrome, no profile restart or operator-tab cleanup. Immediately park every newly created CDP window tiny at the lower-left using `cdp_small_window.small_page` or equivalent `Browser.setWindowBounds` calls. Preview uses another owned context at 390 px emulated viewport, independent of the parked OS window size. Record sanitized scope and captures only.
6. **Recurring freshness.** The six-hour refresh wrapper checks Narvan's registry gate and reads the listed Narvan URL cohort from the normalized catalog using SQLite read-only access. A nonempty cohort of at most 60 URLs is accepted; otherwise it records a Narvan failure rather than silently skipping or refreshing only part of the cohort. Narvan's selected-listing mode (`--force-refresh` with repeated `--url`) requests two aggregate listings plus at most 60 details, without sitemap/category re-inventory. Budget: 80 requests, 300 seconds, one pooled connection, 0.8 s minimum pacing. Seeding the 26 currently qualified products implies at most 28 document requests/run and 112/day over four timer runs; the 29-product qualification source, if seeded in full, would imply 31/run and 124/day. The 60-URL cap gives 248/day. Other agencies continue after Narvan failure. New tour discovery is a separate bounded inventory operation.
7. **Generic match labels.** The private preview exposed an existing raw `query` key in a match chip. Translate that generic key to a Persian user-facing label; retain the match payload and ranking unchanged.

## Risks / Trade-offs

- [Source listing evidence ages out] → Report staged eligibility with its measured timestamp; do not refresh or rewrite source checks merely to reach a target count.
- [Same-name or ambiguous geography] → Match exact reviewed Persian aliases only and record unresolved names; inspect `/places` for Latin/duplicate entries.
- [Default-off Narvan is invisible] → Handoff includes consistent service/refresh enablement, staged rebuild and service deployment order.
- [Narvan cohort grows beyond 60 or catalog seed is absent] → Report `source_failed`; controller reviews the refresh bound while other agencies continue.
- [Projection version mismatch] → Writer and reader move together; the controller rebuilds before restarting the service and retains a rollback copy.
- [Shared CDP lane unavailable] → Leave source/visual verification pending and keep the OpenSpec change active.

## Migration Plan

After controller approval, merge the branch, set `NARVAN_TOURS_ENABLED=1` in the service and refresh environments, selectively import/refresh qualified Narvan bundles, back up and rebuild the live projection with the new reader version, then use the guarded Telegram deploy. Smoke meta, places, search, detail and existing agencies. Roll back the code/environment/catalog backup together if checks fail. No migration runs during this work order.

## Open Questions

The current qualification capture may expire before deployment; the controller must decide whether a bounded Narvan recapture is needed then. No other product decision is outstanding.

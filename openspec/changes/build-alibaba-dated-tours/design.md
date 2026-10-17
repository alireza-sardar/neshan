## Context

The 2026-10-17 qualification archive found 65 dated Isfahan–Kish hotel candidates and two future Russia group departures. Anonymous HTTP worked; route shells and zero-result windows do not qualify. Re-observation remains required before parser implementation.

## Goals / Non-Goals

Build a shared-ABC provider and private gated preview. No checkout, recurring browser automation, production enablement or inferred inventory. Search dates are explicit scopes, not a sweep of speculative windows.

## Decisions

- Observe the hub, one dated package search and group detail/API in an owned parked CDP context. Record seeds, source group ownership and semantic interpretation before mapping.
- Use one pooled aiohttp session, concurrency one initially, minimum 0.9 s inter-request spacing, 15 s request timeout, at most one retry for idempotent transient GET failures, 4 MiB decoded response cap, 120 requests / 300 s default operation budget. The cap was raised from 2 MiB after both reviewed Istanbul rolling-window results failed closed just above that bound; collection remains single-flight and measured. Explicit smaller budgets support cutoff/resume tests. Reject out-of-scope URLs and redirects before following; never import browser cookies or retain transient search keys.
- Persist raw public evidence and a bounded discovery frontier incrementally in a private SQLite archive. Store provider run/checkpoint state separately from the normalized catalog. Discovery checks robots plus the complete discovered sitemap graph and hub/API seeds; distinguish graph completion from requested dated windows and semantic review.
- Group date rows own traveler/occupancy currency components; hotel-package result rows own their hotel and party-specific rate. Preserve source originals and separate mandatory currencies. Unknown flight selections, stays or price basis remain unknown. Stable identities use source product/hotel/date/party identities, never transient search contexts.
- Normalize offline from retained public source blocks with no client/browser construction; missing blocks report recapture_required. Use the base crawl orchestration and versioned checkpoints. A bounded current-cohort refresh renews only explicit reviewed seeds; broad discovery remains separate.
- Current classification requires fresh positive listing, exact future dates, enabled source booking/API availability and no negative override. Evidence lifetime is the shorter of source expiry and 24 h. Source failures do not become empty success. Rejected/past/uncertain evidence remains in the archive with reasons.
- Keep all agency interpretation in the package/search adapter. ALIBABA_TOURS_ENABLED defaults off; common renderer and projection remain unchanged unless an observed shared defect requires a separately specified change. Preview uses only a private catalog and loopback server.
- The scheduled refresh reuses only the three route pages evidenced during qualification: Isfahan–Kish, Tehran–Istanbul and Tehran–Dubai. For each route it requests two exact four-night windows whose departures roll at 14 and 28 days from the refresh date, for the observed two-adult party. The same run refreshes the single current group API page. Empty completed windows are recorded as empty evidence, while drift, incomplete polling or failed windows make the agency step fail without affecting other agencies. The operation remains single-flight with 0.9-second pacing, a 160-request and 600-second ceiling, and a 4 MiB per-response cap. The six-hour scheduler refreshes before the 24-hour listing-freshness boundary; the shorter source result expiry continues to bound package offer visibility.
- Mixed-currency components are ordered by the shared display priority IRR, USD, EUR, then any future code, while remaining separate amounts. Projection emits the same deterministic order and the generic UI sorts defensively for older projection rows. Alibaba group offers expose the source rate title (for example adult double or adult single) as their display label; true choices are not distinguished by invented hotel or board facts. Detail separators are added only when at least one formatted amount exists.
- Keep every hotel-result row as an independent private archive unit, but normalize rows sharing exact origin/destination, source hotel identity and stay duration into one bundle. Each source date/party/rate remains its own departure and offer inside that bundle. Hotel identity or stay-duration differences never merge; differing meal/room facts remain offer-owned accommodation choices. The search projection emits one representative product result with the union of eligible dates and a truthful `from` price when option prices differ, while detail exposes every owned option through the generic picker. Advance the stored projection contract to `offer-search-9`, so an old index fails with the existing rebuild-needed response until the controller performs the required rebuild. This reduces 1,473 observed Istanbul route/date/hotel units to the evidenced route/hotel/stay product count without discarding evidence.
- Profile a fixed offline normalization of the retained 1,505-unit archive before and after grouping. Optimize the measured hot path by writing one validated catalog bundle per group rather than one transaction, full payload compression and projection replacement per hotel/date row. Do not trade source ownership or archive retention for speed.
- Price summaries use layout spacing rather than a literal separator glyph, preventing a visually trailing dot when amounts wrap to another line.

## Observed source contracts (2026-10-17)

An owned Playwright context attached to the existing operator Chrome at `127.0.0.1:9339`; its page was immediately parked at the lower-left with the project helper and only that owned context was closed. No operator tab was touched. The observation covered the public Tours hub, the Isfahan-to-Kish route search, and the Russia northern-lights group detail.

- The hub exposed 39 tour links. The dated hotel flow rendered an exact 30 Mehr through 4 Aban selection, two travelers, one room, package steps and hotel rows. Its anonymous chunk/result API completed with 65 hotel candidates for the exact source-default window.
- The group detail exposed two selectable exact future departures, passenger selection, itinerary/accommodation sections, and a base of 58,900,000 toman plus USD 1,590. The observed group listing API used a future-start filter, nonzero capacity, position at most 100 and nested date/rate population. The detail API populated program, tables, dates and owned price items.
- A hotel route page without a completed dated result does not qualify. Two qualification-audit route windows returned zero results. The provider therefore saves only completed `isFinished`/`hasResult` searches with a source selection identifier.
- The browser supplied semantic discovery only. Recurring capture replays the observed anonymous public API contracts through the bounded HTTP client and never imports cookies, authorization or transient search keys.

The default operation checks `/robots.txt`, the complete default sitemap URL set, the current group listing page and its detail rows, plus one exact source-default domestic dated search. This scope is deliberately finite and does not claim all Alibaba routes, date windows or party configurations.

For an interactive bounded crawl the provider now uses the same production candidate plan: two rolling exact windows for each reviewed route. This is six route/date/party searches, not a scan of the route space. The group API continues to provide its own exact future departure cohort.

## Risks / Trade-offs

API schema/TTL uncertainty → inspect independently before implementation and fail closed on drift. Mixed currencies → no FX conversion or combined comparable IRR price. Broad route/date space → explicit bounded windows and truthful pending scope. New narratives → developer review and source-scoped deterministic rules, no title-based inferred stops.

## Verification and handoff

Fixtures cover ownership, classifier negatives, currencies, injected-clock dates, bounded HTTP/resume and zero-network offline operation. Compare persisted bundles with CDP, measure requests/bytes/elapsed/process CPU/Linux VmHWM, run focused and baseline suites and strict validation. Stage gated preview and parked light/dark UI captures. Keep active until controller approval; production rollout/refresh scheduling remains a later authorized step.

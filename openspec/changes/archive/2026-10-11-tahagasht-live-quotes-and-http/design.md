## Context

The archived audit established anonymous POST `/api/rest/airhotelsearch` followed by `/api/rest/hotelrooms` for domestic, hotel-specific and airline-specific online configurations. Static detail advertisements are not automatically searchable packages. Existing archive/normalized catalog separation, current eligibility, exact locations and private Telegram auth remain authoritative.

## Goals / Non-Goals

Goals: source-associated dated quotations in the app, efficient recurring HTTP collection, bounded resources and extraction health. Excludes booking/payment, arbitrary all-date scans and invented package combinations.

## Decisions

- Fresh attached Playwright/CDP inspection and HTTP comparison precede implementing source payload/schema handling. Record exact observed filters, currencies, matching and empty/error behavior; update this design as contracts are established.
- Use pooled aiohttp with cookie-free requests, bounded streaming bodies (8 MB), connection/concurrency maximum 2, global starts >=0.8s, per-request <=60s, quote deadline <=150s. Bounded admission fails busy rather than queueing unlimited requests. Limit hotels/rooms/flights returned with explicit truncation/partial metadata. Opaque result context stays transient and never enters catalog, UI, logs or fixtures.
- Quotes require explicit future ISO dates and an exact source configuration and room party. Reject unsupported traveler layouts/nationality/currency instead of defaulting silently. Respect hotel tags and airline constraints; absent exact constraints are unavailable/partial, never silently substituted. Return source-derived flight and hotel/meal/room facts with precise monetary basis, timestamps and short expiry; complete totals only when source package association and charge basis are evidenced. Static advertisements retain published display.
- Cache at most 32 compact sanitized exact-parameter results for <=120 seconds with duplicate request coalescing and explicit timestamps/expiry. Persist compact quote observations separately from immutable published catalog; no persistent raw inventory/opaque tokens. Requests affect no Maps quota.
- Prefer direct HTTP for robots/sitemaps/public HTML and native category POST filters. Parse one response at a time using source-owned Python HTML parsing; retain raw sanitized versions and entity fields. Preserve all category occurrences and exact source origins, baseline plus upcoming evidence and sold-out/past rules. Unexpected markup/schema produces failed/partial health instead of an empty successful catalog. Keep an explicit CDP compatibility transport only where observed rendering requirements remain; no silent fallback or substitute browser.
- Discovery/frontier/normalization checkpoint behavior stays resumable and shared ABC-backed. Bounded workers, incremental database writes and no full-archive replay per refresh. Resource verification includes request counts, elapsed time, process peak RSS/CPU on a defined diagnostic workload; shared Chrome cost is separately limited if used.

## Risks / Trade-offs

- Internal API drift → structural validation, safe health errors and source comparison fixtures.
- Broad raw hotel/flight results → exact source constraint matching and separate component labels; no confirmed inventory from published prices.
- Changing inventory → short expiry and source confirmation; no booking guarantee.
- Busy shared lane → retain pending live checks and active change, preserve operator work.

## Migration Plan

Add optional quote capabilities and routes without replacing stored offers; additive private observation storage. Default HTTP only after live parity verification. Preserve explicit browser option for rollback. No credential access or deployed service restart as investigation. Existing Maps providers unchanged.

## Open Questions

Fresh observation will resolve hotel tag lookup, flight selection/price basis, complete room layouts and category filter response semantics before dependent implementation.

## Observed contracts — 11 October 2026

Fresh known-profile CDP trace repeated all three templates and both endpoints; all six anonymous replays returned HTTP 200 (domestic first room result remained explicitly empty). Native DOM domestic card count 24 across five exact origins; anonymous baseline POST for THR returns 11 cards, upcoming POST returns explicit empty. Handler is `/inc/blocks/tours2_filter_handler.php`, serialized categoryId/name/price_min/price_max/sort_by/selected_source_text and upcomingTours=on. Show-more only changes visibility of already-returned DOM cards; Python retains every card before pagination.

Current website FlightHotelResult/HotelRooms/FlightHotelCard components establish: Sync combined payload with conditional tag filter; hotel room request plusFlight=true still returns a hotel-only stay amount, frontend adds selected flight equivFare (fallback totalFare). Source sums room totals for all selected rooms/nights; flight itinerary fare is for the whole party, passenger fares are separately labelled. Never divide by two or assign an inferred per-person room rate. Retain both flight equivFare/totalFare and room finalAmount/amountAfterTax with their labels, and source package-display sum; complete_total stays absent because confirmation is required. Child ages 1–2 use source INF convention, 3–11 CHD; unsupported categories/fractional ages/layouts are rejected. IR nationality/IRR/Economy are supported initial scope.

The hotel suggestion tab uses tags when any hotel tags are returned and falls back to all hotels when tags are absent. We retain explicit matching tag options where available; an absent tag association is labelled unverified/partial, not exact advertised hotel availability. Exact source multi-airport text determines API flags and matching city/airport scope; source UI sometimes broadens those flags, so we constrain to the original source location.

Quote response returns at most 50 eligible hotel choices, 20 flights and 30 rooms; caller selects associated stable public hotel/flight choice IDs and the next request recomputes constraints. Expand only one selected hotel per query. Cache stores compact sanitized results, never opaque context; repeated hotel/flight selection can rerun combined search. A pooled service client is closed at app shutdown. Standalone provider quote closes its owned client after work. Separate bounded SQLite observations retain sanitized results, capped to 256, without modifying catalog history.

Native page/element bounds: body <=8MB, <=100000 parsed elements and nesting <=150; category origins <=32, sitemap graph <=500. Browser compatibility remains explicit; offline entity parsing is Python.

## Final implementation decisions

Source checks resolved the questions above. Parsed snapshot/derived fields preserve browser semantics; all 297 latest archived item captures match after URL serialization/sanitization normalization. Fresh public tour and WordPress canonical pages were compared independently through attached CDP. Source category POST responses contain the complete cards; visibility-only pagination does not require invented page requests.

The compact serialized quote limit is 512 KB (32 cached entries <=16 MB serialized, Python overhead additional); expiry uses one scheduled cleanup and removes idle stale entries. Source children/room layouts were probed explicitly; bed/price-line selection remains unsupported rather than ignored. Code-system/country assertions are checked for origin selection. Source amounts remain decimal strings, including decimal baggage/rating facts where present. A changing selected flight/hotel returns fresh bounded choices and an unavailable-selection message rather than substituting another exact offer. Visible explicit sold-out/past evidence overrides a previous positive card within a run.

HTTP metrics are written into the existing private crawl/category report outputs. Archive discovery and normalization checkpoints remain separate. Python provider discovery streams SQL rows. Explicit browser compatibility closes only owned pages; exiting Playwright detaches and does not close operator Chrome. Existing Maps transport stays unchanged.

Resource evidence uses Linux process VmHWM because inherited getrusage high-water marks in this runner were invalid. Quote CPU/time/request evidence is available; quote peak RAM has that measurement limitation. Collection workload peak is measured independently. These do not assert constant RAM, zero idle RAM or exhaustive inventory. Deployment is outside this development change; isolated app and source checks do not restart deployed services.

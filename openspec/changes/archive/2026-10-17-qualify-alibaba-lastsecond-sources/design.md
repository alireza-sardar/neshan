## Context

This is a source-quality decision, not a provider build. The controller's light HTTP probe found reachable Alibaba and Lastsecond tour pages but did not establish a source contract, bookable departures, or data ownership. The project requires direct known-profile CDP observation and the agency quality matrix before a new provider is approved.

## Goals / Non-Goals

**Goals:** Date and scope a representative sample of each source's listing/detail/schedule/price/hotel/booking templates, internal API traffic, anonymous HTTP feasibility, primary seeds, robots/sitemap status and current-offer evidence. For Lastsecond, distinguish aggregator-owned from underlying-agency facts and duplicate offers.

**Non-Goals:** Build/register a crawler, import any catalog rows, log in, submit a booking/cart/payment, establish inventory for a traveler party or claim complete site coverage from a bounded audit.

## Decisions

- Attach Playwright to the existing Chrome on `127.0.0.1:9339`. Create one owned context/page at a time with `cdp_small_window.small_page`, which immediately parks its window; close only that context. Inspect up to four listing and four detail templates per source, expanding only to resolve a concrete conflicting template. Observe network method, origin/path, query-key names, status/content type and response shape, but retain no headers, cookies, opaque query values, customer data or raw HAR.
- Use single-flight anonymous HTTP probes with at least 0.8-second pacing, a 12-second request timeout, a 2 MiB response cap and at most 24 requests per source. Validate destination and redirects against the source scope. Probe the default sitemap and robots declarations, then follow discovered roots/indexes under a bounded frontier; unresolved children remain pending rather than counted as complete.
- Record each sampled record's public source path, check time, source-owned route/timing/transport/stays/rate/booking facts and classification. Count examined, positively qualified, rejected and unknown per template. Distinguish listing/current evidence from sitemap or SEO metadata.
- Treat Lastsecond as a distributor until its source proves otherwise: record the supplier identity and detail/booking ownership for each sampled offer, whether freshness is first-hand, and any exact overlaps with existing agencies. Inspect public robots and linked terms; do not assume that public reachability grants collection permission.
- Recommend API/HTML collection only where bounded anonymous probes reproduce the CDP-observed public facts. Browser-only/auth/challenge paths become a restriction or blocker, not an invitation to reuse operator cookies.

## Risks / Trade-offs

- **Large sitemap or infinite pagination** → report completed/failed/pending frontier and keep qualification/change partial; a source sample does not prove full discovery.
- **Bot challenge or session-dependent API** → record sanitized status and alternate public page evidence without bypass/login; restrict recommendation.
- **Dynamic prices vary by date/party** → quote only the observed scope, separate package base from extras and keep unobserved combinations unknown.
- **Operator CDP lane occupied** → postpone live observation, preserve the browser and keep the change active.

## Verification and closeout

Record actual navigation/request counts, elapsed time, process CPU/peak RSS when available, source gaps and sanitized examples in `verification.md`. Strictly validate OpenSpec. Archive only if required source observation and acceptance decisions are complete; otherwise keep the change active for the remaining work. No deployment or runtime migration.

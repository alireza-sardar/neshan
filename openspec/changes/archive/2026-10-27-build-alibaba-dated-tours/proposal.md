## Why

Alibaba's qualification audit found anonymous dated hotel-package search and published group departures with coherent source-owned prices. They need a bounded, resumable provider rather than treating route shells as available tours.

## What Changes

- Add an Alibaba BaseTravelCrawler provider, private raw archive, offline normalization and explicit dated search scopes.
- Add a default-off scheduled refresh that derives each reviewed route's offered stay lengths from its no-date search and no-price timetable, then distributes positively available date + stay-length scopes over the four daily runs, covering the complete 30-day publication horizon while removing any scope not refreshed within 24 hours.
- Make shared offer presentation deterministic for mixed currencies and source-distinct rate choices without agency-specific UI branches.
- Keep bounded route + hotel + stay catalog products, but project them into agency-neutral travel-family cards that can summarize multiple dates, hotels and prices without losing the offer-owned date + hotel + room + price relationships.
- Profile and reduce normalization/catalog CPU before enabling the six-hour production refresh.
- Preserve offer-owned hotels, routes, dates, traveler basis and separate currency components; exclude uncertain, stale and closed choices.
- Present canonical place names and Persian semantic price labels while retaining exact source labels and field provenance outside the customer-facing UI.
- Treat non-guaranteed package prices as momentary and changeable, retain their observation/expiry provenance, and verify whether group-tour price components carry any equivalent guarantee claim.
- Keep source result-cache expiry separate from offer freshness: indicative observed prices remain visibly timestamped for the 24-hour offer-evidence window and direct users to Alibaba for confirmation, without sub-hour crawler refreshes.
- Account for every rejected package result with a source-specific reason instead of silently dropping malformed rows.
- Persist exact fresh result-window membership so historical hotel rows remain auditable without re-entering current publication after they disappear from a refreshed response.
- Mirror the public all-group-tours future-date query without position/capacity prefilters, paginate every advertised API page, and classify each tour/date locally so zero-capacity and past choices remain archived with explicit reasons.
- Re-audit every group-tour quality rejection and extract exact origin, accommodation and ordered-route facts from their owning structured table, transport and day-program fields before treating those facts as unknown.
- Diagnose each route/date where timetable availability did not yield a package result, comparing exact chunk/poll parameters with an owned parked source page and retaining the result state or sanitized error instead of reporting an unexplained empty route.
- Replace the false cross-route four-night assumption with source-owned stay lengths while keeping the reviewed two-adult party; preserve each route + hotel + stay length as a separate catalog product while allowing compatible products to share a route + stay UI family.
- Add a generic staged option browser: cards disclose available option counts compactly; detail selects a date first, then shows only hotels/rates available for that date, and finally renders the selected offer's owned room and price facts.
- Add an agency-owned search adapter and default-off ALIBABA_TOURS_ENABLED gate; stage a private unified Tours preview only.
- Record independent parked operator-CDP observations, bounded crawl measurements and source limitations.

## Capabilities

### New Capabilities
- `alibaba-tour-crawler`: bounded discovery, dated collection, source-faithful normalization and gated search integration.

### Modified Capabilities
- `telegram-tour-browser`: compact travel-family cards and dependent date/hotel/rate selection.
- `tour-catalog`: indexed family grouping and same-offer option relationship queries.

## Impact

New agency package, registry entry, fixtures/tests, source diagnostic and documentation. Private data remains under var/alibaba, separate from the catalog. No production enablement, live imports, service changes, merge or deployment. Keep this change active until preview approval.

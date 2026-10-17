## Why

Alibaba's qualification audit found anonymous dated hotel-package search and published group departures with coherent source-owned prices. They need a bounded, resumable provider rather than treating route shells as available tours.

## What Changes

- Add an Alibaba BaseTravelCrawler provider, private raw archive, offline normalization and explicit dated search scopes.
- Add a default-off scheduled refresh for the reviewed group cohort and six rolling package windows across the three evidenced route pages.
- Make shared offer presentation deterministic for mixed currencies and source-distinct rate choices without agency-specific UI branches.
- Consolidate dated hotel evidence into route + hotel + stay products whose owned date/room rates remain selectable in detail, so raw source rows do not become duplicate search cards.
- Profile and reduce normalization/catalog CPU before enabling the six-hour production refresh.
- Preserve offer-owned hotels, routes, dates, traveler basis and separate currency components; exclude uncertain, expired and closed choices.
- Present canonical place names and Persian semantic price labels while retaining exact source labels and field provenance outside the customer-facing UI.
- Add an agency-owned search adapter and default-off ALIBABA_TOURS_ENABLED gate; stage a private unified Tours preview only.
- Record independent parked operator-CDP observations, bounded crawl measurements and source limitations.

## Capabilities

### New Capabilities
- `alibaba-tour-crawler`: bounded discovery, dated collection, source-faithful normalization and gated search integration.

### Modified Capabilities
None. Existing shared normalization, availability, registry and agency-neutral UI contracts are preserved.

## Impact

New agency package, registry entry, fixtures/tests, source diagnostic and documentation. Private data remains under var/alibaba, separate from the catalog. No production enablement, live imports, service changes, merge or deployment. Keep this change active until preview approval.

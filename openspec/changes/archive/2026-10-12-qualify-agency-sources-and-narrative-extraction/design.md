## Context

The retired Hipersia archive demonstrates a source with useful prose facts but no dependable active date/price/inventory context for the Tours experience. In the saved China bundle, the published narrative yields nine days, eight nights, Beijing then Shanghai, two named four-star hotels and transport descriptions; it yields no exact departure, identified origin or price line. The page's update date is publication metadata. Its “plus airfare” note and flight service line need a conflict flag rather than an assumed inclusion rule. The owner supplied the representative HTML excerpt; a fresh live page fetch through the web tool was unavailable. This policy change does not implement or debug a crawler, so no CDP run or site crawl is claimed.

## Goals / Non-Goals

Goals: a reusable go/no-go gate for agency onboarding; a source-specific, auditable current-offer classifier; and guidance for an implementation agent to read narrative pages and encode source-backed fields in efficient deterministic extraction.

Non-goals: changing existing Tahagasht availability logic, reviving Hipersia, implementing Dalahoo, introducing a production LLM call for every tour page, or requiring hotel/room facts for day trips with no accommodation.

## Decisions

- Use a two-level decision. Before building a provider, inspect representative active listing/detail/booking templates through the existing operator CDP lane and record a field/evidence matrix and coverage counts per template: exact source identity; ordered route and origin/end; duration and travel timing; mode and legs; accommodation where applicable; amount/currency/traveler/room and inclusion scope; fresh positive booking evidence. Accept the requested scope only when its mandatory fields can be produced from source evidence. Restrict to a demonstrably supported subset or decline the source otherwise. Unknown facts remain unknown; no arbitrary completeness score hides hard missing fields.
- Separate collection from publication. A crawler can retain bounded historical or rejected source evidence for provenance and resume, but a tour enters the current normalized catalog/app only with positive, fresh, source-specific offer evidence. Proven sold-out/cancelled/all-fixed-dates-past items are excluded from current discovery and detail refresh where safely identifiable. Unknown states stay noncurrent. A legitimate future fixed or active flexible-date offer can survive an empty or broken native upcoming filter if independent positive evidence qualifies it.
- During source investigation, the developer LLM reads the actual rendered text, identifies section boundaries and semantic claims, and writes tested deterministic extraction rules. Textual bullets and day programs count as source structure when their labels/order establish ownership. Source text, group IDs, offsets or selectors, capture time and any conflicts survive extraction. Runtime LLM interpretation is not a default production dependency because it would add latency, memory/cost and uncontrolled drift.
- Treat contradictory statements and precision limits explicitly. Page update dates do not become departures; “or similar” does not guarantee the named hotel; a generic tourist vehicle does not become a bus; a named airline does not establish a flight schedule; a fare described as “plus airfare” cannot be treated as complete when another section appears to include a flight. Hotel names and source prices must be associated with the same package/variant before hotel and price filters select them.
- Keep the source-specific classifier's evidence, age/freshness budget, negative overrides and error behavior in each provider's OpenSpec design and tests. The app retains its existing 24-hour freshness gate; this policy does not impose a universal crawl interval on all agencies.

## Risks / Trade-offs

- Text can be incomplete or contradictory → preserve excerpts and uncertainty; reject filters/publication that require unresolved fields.
- A source can change after the sample → report template coverage and drift, test new representative variants, and fail closed on unrecognized markup.
- Strict acceptance can leave useful archival content unavailable in the app → keep historical evidence separate and allow a narrower, evidenced provider scope.

## Migration Plan

Documentation/spec/skill policy only. Future provider changes use this gate in their own OpenSpec proposal and apply it through attached-CDP observation, fixtures and bounded acceptance. No data migration, runtime deployment or rollback action is needed for this policy update.

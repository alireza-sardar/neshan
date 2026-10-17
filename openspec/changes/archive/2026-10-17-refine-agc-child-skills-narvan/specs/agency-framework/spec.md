## MODIFIED Requirements

### Requirement: Source qualification before agency onboarding
Before implementing or registering a new agency provider for the Tours experience, onboarding SHALL audit representative active listing, detail and booking templates against the requested product and filter fields. The audit SHALL record source evidence and supported/unknown/conflicting status for stable tour identity, exact origin, end and complete source-published ordered intermediate stops, duration and travel timing, transport legs/modes, accommodation for overnight packages, price amount/currency/basis/inclusions, and current-offer evidence. An unknown traveler basis MAY remain explicit on an indicative, noncomparable price when the other positive tour facts qualify. The agency SHALL be accepted only for a scope whose mandatory facts and freshness can be evidenced; otherwise onboarding SHALL narrow the scope or decline the source without inventing facts or a completeness score. A declared agency registration channel plus an owned CTA and fresh positive per-tour listing/status/timing evidence SHALL be evaluated as an equivalent booking signal requiring capacity confirmation; a generic contact link alone SHALL remain insufficient. Audits SHALL distinguish absent source claims from parser omissions and evaluate charge basis through evidenced commerce semantics.

#### Scenario: Narrative tour with missing commercial facts
- **WHEN** a page describes a route, hotel names and transport but provides no qualifying active departure or selectable travel time and no coherent source-owned package price
- **THEN** the audit records the useful narrative facts while declining that page or template for the bookable Tours scope

#### Scenario: Day trip without accommodation
- **WHEN** a current one-day tour does not include an overnight stay
- **THEN** accommodation is marked not applicable rather than fabricated or used as a reason to reject the otherwise evidenced day-trip scope

#### Scenario: Partial agency coverage
- **WHEN** one source template has reliable current dates, routes and prices but another template lacks them
- **THEN** onboarding can accept only the evidenced template with explicit coverage counts and leaves the unsupported template out of active publication

#### Scenario: Registration versus generic contact
- **WHEN** a source explicitly declares tour registration through a channel and the same future in-stock tour has its own action to that channel
- **THEN** onboarding assesses it as a positive registration signal with unconfirmed capacity; a footer link by itself does not qualify another tour

### Requirement: Shared Tours integration handoff
After a registered agency provider emits validated normalized bundles, project agency guidance SHALL route app integration to a shared offer-level workflow. The shared registry SHALL carry its reviewed Persian Tours name, enabled state, adapter reference and display order; onboarding a normal Tours provider SHALL require no shared projection, reader or UI edits. The workflow SHALL map source-evidenced fields and unknowns into the existing Tours contract, preserve offer-owned origins and ordered stops, declare filter and quotation capabilities, enforce positive current-offer eligibility, and verify the agency through the common UI without agency-specific presentation code. It SHALL require a per-filter congruence and geography report, contract and matching regressions, resource measurements, guarded projection/version rollout and a controller-approved deployment handoff.

#### Scenario: New provider ready for Tours
- **WHEN** a new crawler is registered and produces validated `NormalizedTourBundle` records
- **THEN** onboarding uses the shared integration workflow before describing that agency as available in unified Tours

#### Scenario: Source field missing or ambiguous
- **WHEN** an offer lacks evidenced city, schedule, rate, hotel ownership or availability
- **THEN** integration keeps that field unknown, reports the gap and does not invent a value to satisfy a filter or card

#### Scenario: Unified UI integration
- **WHEN** an agency enters the v2 catalog with a Persian name and capability manifest
- **THEN** its agency filter, facets, offer cards and detail are verified in the common UI without agency-specific UI branching

#### Scenario: Projection or agency failure
- **WHEN** a changed projection is incompatible or one agency refresh fails
- **THEN** the workflow requires a versioned rebuild or typed warning path, preserves other eligible agencies and defers publication until the guarded rollout checks pass

#### Scenario: Registry-only Tours onboarding
- **WHEN** a validated provider is registered with Tours metadata and an agency-owned search adapter
- **THEN** the common projection and UI discover it without adding its slug or name to shared agency lists

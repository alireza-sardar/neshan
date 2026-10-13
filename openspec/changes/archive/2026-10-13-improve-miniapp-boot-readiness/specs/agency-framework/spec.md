## MODIFIED Requirements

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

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

### Requirement: Narrative source relationship extraction
Agency onboarding SHALL inspect and evaluate source prose, section headings, bullet lists, daily programs and relevant links as well as HTML tables and JSON. The implementation SHALL derive fields from explicit textual claims and their section/package/day ownership, retain original text and provenance, distinguish included services from optional costs and substitutes, and preserve ordered travel facts when the text establishes chronology. The developer LLM SHALL actively interpret representative unstructured source sections, define their field ownership and evaluate candidate eligibility before implementing extraction. Reviews SHALL distinguish absent or contradictory source evidence from unimplemented normalization and unreviewed candidates, account for requested listing/template coverage, and retain traceable semantic decisions. Ambiguous, contradictory or unstated values SHALL remain unknown or conflicted; a developer LLM's reading SHALL be converted into reproducible bounded extraction rules and source fixtures rather than unsupported runtime inference. Implementations SHALL parse explicit outward origins and ordered visit claims before marking them unknown. Whole-program hash locks SHALL NOT be the default eligibility gate; phrase-scoped evidence, change detection and ambiguity review SHALL preserve unaffected facts.

#### Scenario: China narrative groups
- **WHEN** source text explicitly states nine days/eight nights, four nights in Beijing at a named four-star hotel, four nights in Shanghai at another named four-star hotel, and a numbered day program
- **THEN** the duration, stays and evidenced day/stop order are retained with their source sections, without assigning an unstated departure date, hotel-bound rate or exact airline itinerary

#### Scenario: Conflicting airfare statements
- **WHEN** one section says airfare is additional and another lists round-trip flights among services
- **THEN** the raw claims and conflict are preserved and no complete package-price or inclusion claim is inferred

#### Scenario: Narrative alternatives and vague mode
- **WHEN** text says a named hotel may be replaced by a similar class or refers only to a tourist vehicle
- **THEN** the hotel is recorded as provisional and the unspecified vehicle mode remains unknown

#### Scenario: Parser gap is not source unavailability
- **WHEN** a listed candidate has explicit daily travel and lodging prose but extraction has not interpreted it
- **THEN** the developer LLM reviews those claims and records supported fields or a pending implementation decision rather than asserting that the source tour is unavailable

#### Scenario: Requested domestic listing coverage
- **WHEN** a listing contains multiple executions and distinct overnight programs
- **THEN** onboarding accounts for inspected and unreviewed candidates and interprets distinct relevant templates before claiming completed requested coverage

#### Scenario: Independent narrative edit
- **WHEN** a day program changes descriptive copy but retains explicit departure and visit phrases
- **THEN** those facts remain usable with their own evidence, while real contradictions remain pending review

## ADDED Requirements

### Requirement: Source qualification before agency onboarding
Before implementing or registering a new agency provider for the Tours experience, onboarding SHALL audit representative active listing, detail and booking templates against the requested product and filter fields. The audit SHALL record source evidence and supported/unknown/conflicting status for stable tour identity, exact origin, end and complete source-published ordered intermediate stops, duration and travel timing, transport legs/modes, accommodation for overnight packages, price amount/currency/basis/inclusions, and current-offer evidence. The agency SHALL be accepted only for a scope whose mandatory facts and freshness can be evidenced; otherwise onboarding SHALL narrow the scope or decline the source without inventing facts or a completeness score.

#### Scenario: Narrative tour with missing commercial facts
- **WHEN** a page describes a route, hotel names and transport but provides no qualifying active departure or selectable travel time and no coherent source-owned package price
- **THEN** the audit records the useful narrative facts while declining that page or template for the bookable Tours scope

#### Scenario: Day trip without accommodation
- **WHEN** a current one-day tour does not include an overnight stay
- **THEN** accommodation is marked not applicable rather than fabricated or used as a reason to reject the otherwise evidenced day-trip scope

#### Scenario: Partial agency coverage
- **WHEN** one source template has reliable current dates, routes and prices but another template lacks them
- **THEN** onboarding can accept only the evidenced template with explicit coverage counts and leaves the unsupported template out of active publication

### Requirement: Narrative source relationship extraction
Agency onboarding SHALL inspect and evaluate source prose, section headings, bullet lists, daily programs and relevant links as well as HTML tables and JSON. The implementation SHALL derive fields from explicit textual claims and their section/package/day ownership, retain original text and provenance, distinguish included services from optional costs and substitutes, and preserve ordered travel facts when the text establishes chronology. Ambiguous, contradictory or unstated values SHALL remain unknown or conflicted; a developer LLM's reading SHALL be converted into reproducible bounded extraction rules and source fixtures rather than unsupported runtime inference.

#### Scenario: China narrative groups
- **WHEN** source text explicitly states nine days/eight nights, four nights in Beijing at a named four-star hotel, four nights in Shanghai at another named four-star hotel, and a numbered day program
- **THEN** the duration, stays and evidenced day/stop order are retained with their source sections, without assigning an unstated departure date, hotel-bound rate or exact airline itinerary

#### Scenario: Conflicting airfare statements
- **WHEN** one section says airfare is additional and another lists round-trip flights among services
- **THEN** the raw claims and conflict are preserved and no complete package-price or inclusion claim is inferred

#### Scenario: Narrative alternatives and vague mode
- **WHEN** text says a named hotel may be replaced by a similar class or refers only to a tourist vehicle
- **THEN** the hotel is recorded as provisional and the unspecified vehicle mode remains unknown

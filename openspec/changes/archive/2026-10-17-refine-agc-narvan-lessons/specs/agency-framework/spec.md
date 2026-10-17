## MODIFIED Requirements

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

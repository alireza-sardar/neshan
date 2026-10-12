## MODIFIED Requirements

### Requirement: Unified search fact fidelity
Search projections SHALL retain offer-owned origin city separately from verbatim meeting points, reviewed canonical places and unresolved ordered stops, explicit duration counts/flexibility/buckets, fixed/window/on_request/unknown date kinds with ISO and Jalali parts when evidenced, evidence-derived trip kinds and observed availability times. No unsupported city, chronology, nights or country SHALL be invented.

Reviewed exact aliases SHALL carry provenance and preserve ambiguous resolution status. Explicit source visited regions SHALL remain separate from transit stop parents. Reviewed promotional or airline-logo assets SHALL be marked generic when exposed as a card image.

#### Scenario: Unresolved meeting point
- **WHEN** a Dalahoo address has no explicit city or reviewed exact gazetteer mapping
- **THEN** origin city remains null and the original address remains meeting_point

#### Scenario: Reviewed address and ordered stops
- **WHEN** a source address or stop exactly resolves to a reviewed gazetteer entry
- **THEN** its canonical identity and evidenced parents are retained with provenance and source stop order

#### Scenario: Flexible and one-day timing
- **WHEN** Tahagasht requires user-selected dates or Dalahoo explicitly publishes one-day zero-night timing
- **THEN** date maps to on_request or duration maps to day_trip respectively without inferring other night counts

#### Scenario: Source visited province is not a transit province
- **WHEN** a Dalahoo trip explicitly names a visited province but its ordered program crosses other provinces
- **THEN** visited regions are separate destination facts and do not overwrite stop-specific gazetteer parents

#### Scenario: Ambiguous exact alias
- **WHEN** a stop has multiple eligible exact canonical identities and no disambiguating source evidence
- **THEN** it remains unresolved with an ambiguous resolution status and no fuzzy guess

#### Scenario: Unowned schedule
- **WHEN** an offer has no owned schedule and no single unambiguous product-level flexible schedule
- **THEN** its date kind is unknown with no invented start date

#### Scenario: Repeated promotional graphic
- **WHEN** a source image is a reviewed generic flight graphic or airline logo
- **THEN** the card image carries generic true

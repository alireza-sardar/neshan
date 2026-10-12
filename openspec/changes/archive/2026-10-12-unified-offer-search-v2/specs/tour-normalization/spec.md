## ADDED Requirements

### Requirement: Unified search fact fidelity
Search projections SHALL retain offer-owned origin city separately from verbatim meeting points, reviewed canonical places and unresolved ordered stops, explicit duration counts/flexibility/buckets, fixed/window/on_request dates with ISO and Jalali parts, evidence-derived trip kinds and observed availability times. No unsupported city, chronology, nights or country SHALL be invented.

#### Scenario: Unresolved meeting point
- **WHEN** a Dalahoo address has no explicit city or reviewed exact gazetteer mapping
- **THEN** origin city remains null and the original address remains meeting_point

#### Scenario: Reviewed address and ordered stops
- **WHEN** a source address or stop exactly resolves to a reviewed gazetteer entry
- **THEN** its canonical identity and evidenced parents are retained with provenance and source stop order

#### Scenario: Flexible and one-day timing
- **WHEN** Tahagasht requires user-selected dates or Dalahoo explicitly publishes one-day zero-night timing
- **THEN** date maps to on_request or duration maps to day_trip respectively without inferring other night counts

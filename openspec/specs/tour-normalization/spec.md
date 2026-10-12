# tour-normalization Specification

## Purpose

Represent tours as validated source-based products, choices, departures, transport, prices and evidence.
## Requirements
### Requirement: Associated domain entities
Normalized bundles SHALL distinguish product, variant, departure, accommodation, transport and offer entities with validated same-bundle references.

#### Scenario: Mismatched offer
- **WHEN** an offer references an absent accommodation or another product
- **THEN** bundle validation rejects the association

### Requirement: Source exact locations
Normalization SHALL retain supplied origin city/airport codes, bilingual names and published aliases without guessing departure or destination from a tour title.

#### Scenario: Blank detail origin
- **WHEN** the detail page lacks an origin but an actual card supplies source airport metadata
- **THEN** the exact card origin is retained

#### Scenario: Missing source location
- **WHEN** no explicit location data exists
- **THEN** the location remains unknown

### Requirement: Ordered destination stays
Explicit itinerary nights/city clauses SHALL define all destination stays in source order, overriding connecting-flight arrival cities.

#### Scenario: Four China stops
- **WHEN** the itinerary lists Beijing, Zhangjiajie, Hangzhou and Shanghai in that order
- **THEN** all four destination stops remain in that order

#### Scenario: Connecting flight
- **WHEN** a flight connects through another city before an itinerary stay
- **THEN** the layover is not added as a tour stop

### Requirement: Origin alternatives and returns
Multiple source origins SHALL remain alternatives, and a return destination SHALL be added only from explicit inbound evidence.

#### Scenario: Alternate departure cities
- **WHEN** cards offer Tehran and Tabriz departures
- **THEN** they are represented as alternatives rather than sequential itinerary stops

#### Scenario: No inbound segment
- **WHEN** only outbound transport is published
- **THEN** no return city is invented

### Requirement: Unknown route order
Hotel-city fallback sets SHALL retain unknown route order where no explicit itinerary sequence exists.

#### Scenario: Alternative hotels
- **WHEN** hotels in several cities lack a published itinerary order
- **THEN** the cities stay unordered and are not presented as a confirmed ordered route

### Requirement: Calendar fidelity
Date normalization SHALL retain original text/calendar/precision and convert only valid explicitly year-qualified dates, never assigning a missing year.

#### Scenario: Yearless month
- **WHEN** a source says ویژه دی without a year
- **THEN** no exact Gregorian departure is fabricated

#### Scenario: Explicit Jalali day
- **WHEN** a valid Jalali date with its year is supplied
- **THEN** the derived Gregorian date records the conversion method

### Requirement: Money and unknown fidelity
Money SHALL use decimal strings with original units/conversion evidence, preserving unknown amounts and explicit zero distinctly.

#### Scenario: Toman source
- **WHEN** a known source amount is in toman
- **THEN** its IRR normalization records the factor of ten and original amount

#### Scenario: Float money input
- **WHEN** a bundle supplies a floating-point money value where an exact decimal is required
- **THEN** validation rejects it

### Requirement: Unmapped facts and provenance
Internal bundles SHALL retain unmapped source fields and field evidence while leaving unsupported hotels, services, policies and price facts unknown.

#### Scenario: Payment text
- **WHEN** a source publishes a payment condition
- **THEN** it is retained as policy rather than interpreted as a discount

### Requirement: Evidenced category rate context
Category offers SHALL normalize explicitly captured price units with original-unit evidence, preserve published price labels, and retain category provenance without assigning absent hotel/traveler context. Known starting prices SHALL retain starting-price semantics; unknown amounts/units SHALL not become exact rates.

#### Scenario: Repeated starting advertisement
- **WHEN** three category occurrences advertise the same package starting at a known toman amount without a hotel name
- **THEN** three evidenced category observations remain, normalized to IRR with the factor of ten, labelled as starting prices and unbound to hotels/traveler basis

#### Scenario: Zero and unknown
- **WHEN** a captured amount is explicitly zero or missing
- **THEN** zero remains a known amount and missing amounts remain unpriced

### Requirement: Published daily program fidelity
Tour products SHALL retain published daily program entries as ordered itinerary records with field evidence, without representing those entries as hotels or inventing locations, dates or price associations. When the source distinguishes fragments within a day, the normalized description SHALL preserve their order and readable line boundaries while retaining original source text in evidence.

#### Scenario: Source itinerary day
- **WHEN** a published program lists a day title and description
- **THEN** the normalized product itinerary contains that entry in order, and its text is not a hotel choice

#### Scenario: Structured source fragments
- **WHEN** one published day distinguishes narrative, an icon-adjacent label and subsequent detail
- **THEN** the normalized description keeps each meaningful fragment in source order on separate lines without inserting or dropping substantive words

### Requirement: Published accommodation combinations
Source-published hotel combinations SHALL normalize into distinct accommodation options containing every evidenced hotel stay in source order. Detail traveler rates SHALL bind to the originating source combination rather than be joined solely by hotel name. Each hotel's individual city, stars, meals and provenance SHALL remain distinct; absent facts SHALL remain unknown. A complete explicitly published fixed package hotel group SHALL also bind its package-level traveler table to one fixed accommodation option; partial membership SHALL remain unbound.

#### Scenario: Two-city hotel combination
- **WHEN** one source card publishes Royal Paradise in Phuket and Centara Pattaya in Pattaya with shared traveler rates
- **THEN** one accommodation option contains both evidenced stays and its rates reference that option

#### Scenario: Repeated hotel across alternatives
- **WHEN** two source cards share a Phuket hotel but pair it with different Pattaya hotels and rates
- **THEN** each combination and its own rates remain independently associated

#### Scenario: Missing source combination
- **WHEN** a rate lacks an unambiguous source card or legacy hotel reference
- **THEN** it remains unbound without assigning other hotels or guessing a combination

#### Scenario: Single package table with fixed hotels
- **WHEN** one package traveler table explicitly shares a complete fixed hotel section
- **THEN** one fixed accommodation option retains all source hotel members and the table references it

#### Scenario: Partial fixed membership
- **WHEN** captured fixed group membership fails its expected cardinality
- **THEN** rates remain unbound and no neighboring hotel is substituted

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


## MODIFIED Requirements

### Requirement: Published daily program fidelity
Tour products SHALL retain published daily program entries as ordered itinerary records with field evidence, without representing those entries as hotels or inventing locations, dates or price associations. When the source distinguishes fragments within a day, the normalized description SHALL preserve their order and readable line boundaries while retaining original source text in evidence.

#### Scenario: Source itinerary day
- **WHEN** a published program lists a day title and description
- **THEN** the normalized product itinerary contains that entry in order, and its text is not a hotel choice

#### Scenario: Structured source fragments
- **WHEN** one published day distinguishes narrative, an icon-adjacent label and subsequent detail
- **THEN** the normalized description keeps each meaningful fragment in source order on separate lines without inserting or dropping substantive words

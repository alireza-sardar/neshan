## ADDED Requirements

### Requirement: Published daily program fidelity
Tour products SHALL retain published daily program entries as ordered itinerary records with field evidence, without representing those entries as hotels or inventing locations, dates or price associations.

#### Scenario: Source itinerary day
- **WHEN** a published program lists a day title and description
- **THEN** the normalized product itinerary contains that entry in order, and its text is not a hotel choice

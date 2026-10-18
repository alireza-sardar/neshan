## ADDED Requirements

### Requirement: Search-window price provenance
Catalog offers sourced from a dynamic search SHALL retain the source price basis,
guarantee state and observation time. A source-marked non-guaranteed price SHALL
remain non-guaranteed and SHALL not be converted or merged with another currency.

#### Scenario: Time-sensitive room rate
- **WHEN** the source marks a room price as changeable or non-guaranteed
- **THEN** the normalized offer identifies it as time-sensitive with its observation time

### Requirement: Cached dynamic option facts
Catalog publication for a source with dynamic package options SHALL retain only
facts collected during periodic refresh: selected dates, hotels, rooms, flight
legs and seats, capacity when published, availability, and source-returned
per-traveler price lines with their observation time. A user-time search,
option selection or party calculation SHALL read the catalog/projection and
MUST NOT call the agency site or API.

#### Scenario: Unavailable traveller category
- **WHEN** a source refresh did not return a price row for a requested traveller category or occupancy
- **THEN** the application reports that cached rate as unavailable and does not query the agency during the interaction


### Requirement: Cached source-owned dynamic choices
A dynamic package crawler SHALL cache every source-returned selected-flight and
room choice it publishes, including room/board/price/stock ownership, source
flight identifiers and material flight facts. A fixed-party source total SHALL
remain fixed-party; the catalog MUST NOT represent it as a traveller-rate
matrix without source traveller rows.

#### Scenario: Distinct room alternatives
- **WHEN** a completed search option has several source room choices with distinct board, price or stock
- **THEN** the cached catalog retains distinct owned options without a user-time agency request

#### Scenario: Two-adult search total
- **WHEN** the source supplies only a two-adult package total
- **THEN** the catalog retains its fixed party basis and does not calculate child or infant prices

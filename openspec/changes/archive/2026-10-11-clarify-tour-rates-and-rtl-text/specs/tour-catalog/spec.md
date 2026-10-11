## ADDED Requirements

### Requirement: Inspectable offer rate context
The catalog SHALL expose a queryable current offer/rate/stay projection identifying the product, offer, price line, ordered accommodation stay, hotel, meal/nights and known traveler/room/bed/charge rules, retaining original price labels and decimal component arrays. Unbound offers SHALL remain visible with explicit unbound association status and null hotel facts. Installing the projection SHALL preserve normalized payloads, source evidence and immutable history.

#### Scenario: Hotel-bound rate
- **WHEN** two hotels publish separate traveler rates
- **THEN** projection rows join each rate only to its offer's associated hotel/stays, retaining stay ordinal

#### Scenario: Unbound or multi-stay rate
- **WHEN** an offer has no accommodation or has multiple ordered stays
- **THEN** it appears with null hotel context or one ordered row per stay respectively, without assigning an invented hotel or summing duplicated rates

#### Scenario: Existing catalog installation
- **WHEN** the additive projection is installed on an existing catalog
- **THEN** source amounts, normalized records and retained history remain unchanged

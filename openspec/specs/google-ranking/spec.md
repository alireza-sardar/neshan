# google-ranking Specification

## Purpose

Explain product-derived sorting of source candidates without implying Google verification or private analytics.

## Requirements
### Requirement: Relevance diagnostics
The system SHALL retain all candidates with direct, mixed or source-search-only relevance evidence rather than silently deleting weak matches.

#### Scenario: Mixed boardgame venue
- **WHEN** a game-net title appears for a boardgame query
- **THEN** mixed-use evidence is shown and the candidate stays reviewable

### Requirement: Reputation smoothing
Reputation ranking SHALL use adjusted_rating=(n*R+m*C)/(n+m), with default smoothing 20 and an explicit fixed or rating-count-weighted candidate prior.

#### Scenario: Small sample
- **WHEN** two candidates have different rating counts
- **THEN** each adjusted score and rating contribution are explained

#### Scenario: Missing valid rating
- **WHEN** a candidate lacks a valid 1–5 rating and positive count
- **THEN** quality score is null and it remains in the unrated group

### Requirement: Visibility ranking
Visibility SHALL use the displayed aggregate rating count without treating captured review/photo counts as visits, sales or score bonuses.

#### Scenario: Count without average
- **WHEN** a positive displayed rating count exists but average rating is absent
- **THEN** visibility can score the count while adjusted quality stays null

### Requirement: Nearby ranking
Nearby SHALL require a valid latitude/longitude origin and use great-circle distance with exponential proximity, default distance scale 5 km and weight 0.4.

#### Scenario: Missing origin
- **WHEN** nearby ranking is requested without an origin
- **THEN** validation fails before browser work

#### Scenario: Missing coordinates
- **WHEN** a rated place lacks coordinates
- **THEN** it remains in the missing-coordinates group without an invented distance

### Requirement: Deterministic grouping
Rankings SHALL default to relevance-group priority, expose an option to disable it, and break ties deterministically by secondary metrics, title and ID.

#### Scenario: Title mode
- **WHEN** title ranking is requested
- **THEN** all candidates use alphabetical ordering and quality rank is null

### Requirement: Offline reranking preservation
Saved exports SHALL be rerankable without browser/network work or changing observations, place IDs, coverage, completeness or checkpoint identity.

#### Scenario: Rerank cached export
- **WHEN** visibility replaces reputation for a saved file
- **THEN** only product ranking/order changes and the source file can be preserved using a separate output


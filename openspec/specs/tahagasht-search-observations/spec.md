# tahagasht-search-observations Specification

## Purpose

Preserve explicitly performed dated flight/hotel searches independently of published tour package offers.

## Requirements
### Requirement: Explicit search work
Dated flight/hotel search auditing SHALL remain a separate command with explicit search parameters rather than an automatic side effect of category collection.

#### Scenario: Category crawl
- **WHEN** a category inventory is refreshed
- **THEN** the independent dated flight/hotel searches are not launched by that action

### Requirement: Poll response aggregation
Search normalization SHALL retain observed poll chunks and full available flight/hotel records with their search association.

#### Scenario: Chunked hotel results
- **WHEN** hotel results arrive in multiple captured poll chunks
- **THEN** normalized records preserve supplied hotel details and association to that search

### Requirement: Package separation
Independent flight and hotel observations SHALL not be combined into advertised package offers or exact package quotes without source package evidence.

#### Scenario: Matching dates alone
- **WHEN** a flight and a hotel share dates and destination
- **THEN** their coincidence does not create a tour package offer

### Requirement: Unknown monetary fields
Source search monetary values SHALL preserve known zero, unknown/unavailable amounts and original currency semantics separately.

#### Scenario: Missing fare
- **WHEN** a captured fare is unavailable
- **THEN** it stays unavailable instead of becoming zero


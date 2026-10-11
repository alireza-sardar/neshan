# telegram-results Specification

## Purpose

Present private live/cached Maps results in the Persian interface and allow quota-free saved-result exploration.
## Requirements
### Requirement: Live state streaming
Authenticated job views SHALL show queue position, elapsed time, action/enrichment progress and available records through WebSockets with polling fallback.

#### Scenario: WebSocket unavailable
- **WHEN** the stream disconnects
- **THEN** the client can poll every four seconds

#### Scenario: Writer holds checkpoint
- **WHEN** live results are read while the crawler writes
- **THEN** read-only snapshots do not take its exclusive writer lock

### Requirement: Restore job state
Reopening the Mini App SHALL restore persisted jobs/results and relevant countdowns without starting a duplicate crawl.

#### Scenario: Close while searching
- **WHEN** a user closes and reopens the app during collection
- **THEN** the existing job continues and its state returns

### Requirement: Source-aware cards
Result cards SHALL present supplied business facts, source media links and relevance/completeness labels without fabricated facts or progress percentages.

#### Scenario: Limited review collection
- **WHEN** only some reviews were collected
- **THEN** the card exposes those reviews and collection limitations

### Requirement: Offline result interaction
Filtering, pagination and the four product ranking modes SHALL operate on saved results without crawl quota use.

#### Scenario: Nearby rerank
- **WHEN** the user selects nearby order for existing results
- **THEN** the configured city center is used for straight-line distance without a new search

### Requirement: Explicit shared saved search
Only the explicitly designated Tehran travel-agency saved search SHALL be shared independently of its original job retention, labelled with query, city, capture time and coverage.

#### Scenario: Original job removed
- **WHEN** the original job ages out
- **THEN** the separate saved-search copy remains browsable without quota

#### Scenario: Other user queries
- **WHEN** a private non-designated search completes
- **THEN** it is not added to the public saved-search list

### Requirement: Demo download restriction
The demo SHALL omit a JSON download button and deny its authenticated download endpoint with HTTP 403.

#### Scenario: Direct download request
- **WHEN** an authenticated user calls the download route
- **THEN** HTTP 403 is returned

### Requirement: Persian responsive interface
The UI SHALL support RTL Persian text, locally served fonts, mobile/desktop layouts, keyboard focus and reduced-motion preference.

#### Scenario: Narrow phone view
- **WHEN** results are viewed in a mobile viewport
- **THEN** cards and controls remain usable without horizontal page overflow

### Requirement: Mixed-direction result text fidelity
Shared dynamic result descriptions and list items SHALL preserve source characters and logical order while isolating Latin phrases and numeric expressions inside the Persian RTL interface, using safe text nodes and RTL list alignment.

#### Scenario: Mixed review or detail list
- **WHEN** a result description/list contains English phrases, Persian prose, numbers or literal HTML-like characters
- **THEN** the source text remains literal and readable with stable number/phrase order and no horizontal overflow


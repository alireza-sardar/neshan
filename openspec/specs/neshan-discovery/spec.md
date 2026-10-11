# neshan-discovery Specification

## Purpose

Discover source search candidates using observed Neshan web contracts and a bounded geographic queue.

## Requirements
### Requirement: Observed query contract
Neshan discovery SHALL correlate the initial UI response with the exact submitted query and use the observed client contract for subsequent same-origin reads.

#### Scenario: Exact seed query
- **WHEN** multiple search responses arrive while submitting داروخانه
- **THEN** the matching query seed is used and unrelated responses are ignored

### Requirement: Envelope validation
Neshan decoding SHALL reject malformed or changed response envelopes with an explicit protocol error.

#### Scenario: Unicode payload
- **WHEN** a valid rotated Base64 envelope contains Persian place names
- **THEN** the JSON is decoded without losing Unicode

#### Scenario: Invalid wrapper
- **WHEN** the envelope offset or decoded JSON is invalid
- **THEN** no invented place records are emitted

### Requirement: Baseline and refinement
Discovery SHALL search a planned baseline grid independent of sparse query yield and refine locally capped tiles within configured depth limits.

#### Scenario: Sparse first tile
- **WHEN** the first tile returns few records
- **THEN** other planned baseline tiles remain scheduled

#### Scenario: Nominal cap
- **WHEN** a generic response reaches or exceeds the observed 30-record cap
- **THEN** the tile is treated as potentially limited and eligible for refinement

### Requirement: Category inference boundary
Automatic category discovery SHALL use only exact observed category-label matches and preserve arbitrary free-text query intent.

#### Scenario: Exact category
- **WHEN** a query equals an observed pharmacy label
- **THEN** the matching category list can supplement generic discovery

#### Scenario: Named business
- **WHEN** a query contains a category word as part of a business name
- **THEN** it is not broadened automatically into all businesses of that category

### Requirement: Coverage diagnostics
Discovery SHALL report local/out-of-tile results, discarded outside-area points, pending/limited tiles and stop reasons without declaring an exhaustive ranked-source inventory.

#### Scenario: Outside tile inside scope
- **WHEN** a source result is outside the queried tile but inside the overall scope
- **THEN** it remains a candidate and its out-of-tile sighting is reported

#### Scenario: Queue exhausted
- **WHEN** all configured work finishes
- **THEN** bounded completion is reported while exhaustive remains false


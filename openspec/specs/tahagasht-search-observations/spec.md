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

### Requirement: Source-associated dated tour quotations
Tahagasht SHALL quote only source-evidenced online tour configurations for explicit future dates and a validated exact party, preserving origin/destination, hotel tags and airline constraints. Unsupported static advertisements or unsupported party/options SHALL return explicit unsupported results. Flights and rooms SHALL retain exact source associations and monetary charge bases; incomplete or unobserved components SHALL not yield fabricated package totals.

#### Scenario: Online domestic configuration
- **WHEN** an exact published online configuration is queried with dates and a supported room party
- **THEN** the provider requests its observed combined search and selected hotel room flow and returns matching source facts with query association

#### Scenario: Advertised airline absent
- **WHEN** raw results contain flights but none satisfy the configured airline
- **THEN** alternatives are not returned as an exact matching available package

#### Scenario: Empty nested room result
- **WHEN** HTTP succeeds but room inventory is empty or reports failure
- **THEN** the quote does not claim a usable hotel room or complete package total

#### Scenario: Static advertisement
- **WHEN** a package has no evidenced online search configuration
- **THEN** quote status is unsupported and its published prices remain separate

### Requirement: Bounded private quote lifecycle
Live quotation SHALL use bounded paced requests, payloads, concurrency, admission, output and exact-parameter short-lived caches. Responses SHALL identify observed/expiry times and confirmation requirements; persistent observations and UI SHALL exclude opaque source contexts, credentials and raw inventories. Cancelled/error work SHALL release owned resources and stale cached results SHALL not claim fresh inventory.

#### Scenario: Duplicate and expired query
- **WHEN** identical requests arrive together or after cache expiry
- **THEN** concurrent work is coalesced and expired observations trigger new collection rather than refresh their old timestamps

#### Scenario: Budget or schema drift
- **WHEN** upstream content exceeds bounds or expected schema/units change
- **THEN** results report failed/partial coverage without publishing invented amounts


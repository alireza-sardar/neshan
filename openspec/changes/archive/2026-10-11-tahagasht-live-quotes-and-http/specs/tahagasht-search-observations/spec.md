## ADDED Requirements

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

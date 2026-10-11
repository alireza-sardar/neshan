## ADDED Requirements

### Requirement: Efficient verified public HTTP collection
Recurring Tahagasht collection SHALL prefer verified pooled HTTP requests for public pages, robots/sitemaps and native category filters, with bounded workers, paced starts, payloads, retries, deadlines and request budgets. It SHALL preserve resumability, immutable sanitized source versions, all observed card occurrences and exact origin checks. Browser compatibility work SHALL be explicit and bounded where rendering is required.

#### Scenario: Category baseline and upcoming results
- **WHEN** an origin has baseline cards and an empty successful native upcoming filter
- **THEN** independent qualifying published availability is retained and the native filter observation remains evidenced

#### Scenario: Unexpected empty markup
- **WHEN** a response lacks expected listing markup and an explicit empty result
- **THEN** extraction health is failed/partial and previously valid category data is not silently replaced with an empty success

#### Scenario: Interrupted HTTP run
- **WHEN** a budget cutoff or cancellation interrupts collection
- **THEN** completed observations remain persisted and unfinished work resumes without a full archive scan

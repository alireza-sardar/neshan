## MODIFIED Requirements

### Requirement: CLI and local agent interface
Catalog interfaces SHALL support import, search, get, offers, evidence, source, compare, quote, schema, export, verify and report through documented CLI/local HTTP routes. Search and offer access SHALL apply origin constraints to each offer’s identified origin, falling back to product origins only for offers without an identified origin, using the existing location matching semantics. Search results SHALL expose effective origins and departures associated with the matching offers, without borrowing a different origin’s offers or schedules.

#### Scenario: Local tooling
- **WHEN** GET /v1/tools and POST /v1/search are requested
- **THEN** tool schemas and validated search responses are available

#### Scenario: Invalid request
- **WHEN** a malformed comparison or quotation request is posted
- **THEN** a validation error is returned

#### Scenario: Owned catalog origin
- **WHEN** a product lists origins A and B and an offer identifies B
- **THEN** search and constrained offer access for A exclude that offer even if its other constraints match

#### Scenario: Catalog origin fallback
- **WHEN** an offer does not identify an origin
- **THEN** its product origin alternatives remain available for matching and the returned schedule retains only applicable offer departures

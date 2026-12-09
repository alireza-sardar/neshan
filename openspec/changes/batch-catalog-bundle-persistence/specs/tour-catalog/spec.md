## ADDED Requirements

### Requirement: Atomic bounded bundle persistence
The catalog SHALL persist a logical normalized tour bundle in bounded batches
without exposing any batch until all expected validated batches and their
membership manifest commit atomically. A failed replacement SHALL leave the
previous complete bundle version readable.

#### Scenario: Large complete bundle commits
- **WHEN** a validated logical bundle exceeds the configured batch size
- **THEN** the catalog stages every association-safe batch and publishes one
  complete logical product only after the final membership manifest validates

#### Scenario: Replacement batch fails
- **WHEN** an expected batch fails validation or persistence before the final
  manifest commits
- **THEN** no staged replacement data is visible and the prior complete bundle
  remains the catalog version

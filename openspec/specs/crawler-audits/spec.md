# crawler-audits Specification

## Purpose

Produce reproducible sanitized evidence for protocol behavior, state integrity and bounded acceptance.

## Requirements
### Requirement: Sanitized capture
Audit outputs SHALL redact private browser/request identity and mark unavailable bodies, capped content and unknown timing as limitations.

#### Scenario: Sensitive request capture
- **WHEN** HAR evidence includes an authenticated source request
- **THEN** credentials and private identity are not retained in exported audit evidence

### Requirement: Integrity verification
Integrity checks SHALL detect inconsistent place/entity IDs, orphan associations, invalid job state, duplicate media identities and corrupted catalog source checksums.

#### Scenario: Corrupted evidence
- **WHEN** stored original tour source bytes no longer match their checksum
- **THEN** verification reports the mismatch instead of validating the catalog

### Requirement: Isolated live acceptance
Live acceptance helpers SHALL use their documented diagnostic checkpoints and preserve customer checkpoints and operator tabs.

#### Scenario: Budget cutoff/resume probe
- **WHEN** a diagnostic crawl stops and resumes
- **THEN** the helper verifies retained records and pending work without replacing the customer checkpoint

### Requirement: Evidence limitations
Audit reports SHALL retain observation date, scope, budgets, failures and deferred checks without converting sample success into provider-wide guarantees.

#### Scenario: Shared lane occupied
- **WHEN** a planned live audit encounters an active crawl
- **THEN** the live check is deferred/reported and the existing crawl remains untouched


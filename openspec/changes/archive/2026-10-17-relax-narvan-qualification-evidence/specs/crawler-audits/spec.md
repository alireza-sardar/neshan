## MODIFIED Requirements

### Requirement: Evidence limitations
Audit reports SHALL retain observation date, scope, budgets, failures and deferred checks without converting sample success into provider-wide guarantees. Agency qualification audits SHALL report a dated rejection funnel from captured candidates through past, sold-out, listed future and current offers, with per-reason counts, and investigate any reason that alone excludes most live candidates. Commands documented as offline SHALL be tested to make zero network requests.

#### Scenario: Shared lane occupied
- **WHEN** a planned live audit encounters an active crawl
- **THEN** the live check is deferred/reported and the existing crawl remains untouched

#### Scenario: Dominant rejection reason
- **WHEN** one classifier reason excludes most listed future unsold candidates
- **THEN** the audit tests representative source evidence and parser coverage before declaring the source unsuitable

#### Scenario: Offline command makes a request
- **WHEN** an archive-normalize command attempts HTTP despite its offline contract
- **THEN** verification fails and reports the defect and affected workload

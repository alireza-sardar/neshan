## MODIFIED Requirements

### Requirement: Evidence limitations
Audit reports SHALL retain observation date, scope, budgets, failures and deferred checks without converting sample success into provider-wide guarantees.

#### Scenario: Shared lane occupied
- **WHEN** a planned live audit encounters an active crawl
- **THEN** the live check is deferred/reported and the existing crawl remains untouched


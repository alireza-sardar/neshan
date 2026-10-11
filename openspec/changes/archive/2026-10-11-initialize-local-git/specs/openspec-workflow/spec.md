## MODIFIED Requirements

### Requirement: Durable policy ownership
The mandatory workflow rule SHALL remain in root repository instructions and project context outside generated files/legacy marker blocks.

#### Scenario: Generated skills refresh
- **WHEN** OpenSpec-generated integration files are later regenerated
- **THEN** the root project rule and project artifacts remain durable

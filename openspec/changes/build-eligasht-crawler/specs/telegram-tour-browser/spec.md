## ADDED Requirements

### Requirement: Dynamic-price confirmation label
The common Tours UI SHALL render a non-guaranteed per-person source price as a
time-sensitive price with a source confirmation link, without exposing source
API keys or agency-specific UI branches.

#### Scenario: Non-guaranteed package rate
- **WHEN** an offer's normalized price is marked non-guaranteed
- **THEN** its card can identify that the price may change and link to the public source page

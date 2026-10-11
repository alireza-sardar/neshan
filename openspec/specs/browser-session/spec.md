# browser-session Specification

## Purpose

Attach to the operator browser while protecting existing tabs and private browser identity.

## Requirements
### Requirement: Loopback attachment
The system SHALL accept only a loopback HTTP CDP endpoint with an explicit port and no credentials, query, fragment or non-root path.

#### Scenario: Remote endpoint rejected
- **WHEN** a caller supplies https://example.com or an endpoint with embedded credentials
- **THEN** validation fails before browser work

#### Scenario: Local aliases accepted
- **WHEN** a caller supplies http://localhost:9339 or http://127.0.0.1:9339
- **THEN** the existing local Chrome can be attached

### Requirement: Owned resource cleanup
The system SHALL close resources it creates and disconnect its attachment while preserving the operator browser and pre-existing tabs.

#### Scenario: Success cleanup
- **WHEN** a bounded crawl finishes
- **THEN** owned pages close and operator targets remain available

#### Scenario: Cleanup failure isolation
- **WHEN** one owned resource fails to close
- **THEN** cleanup attempts the other owned resources and reports sanitized warnings

### Requirement: Private identity exclusion
Normal exports and checkpoints SHALL exclude cookies, authorization headers, browser UUIDs, account state and tracking/claim tokens.

#### Scenario: Authenticated source observation
- **WHEN** a source response contains public business data and private session values
- **THEN** only whitelisted public facts and sanitized diagnostics are exported

### Requirement: No challenge solving
The system SHALL stop collection with retained partial results when source access or consent requires operator action.

#### Scenario: Consent challenge
- **WHEN** Google presents a consent/access challenge
- **THEN** the run reports the challenge and saved cooldown without bypassing or solving it


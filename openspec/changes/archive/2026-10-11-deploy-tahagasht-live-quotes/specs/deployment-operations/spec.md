## MODIFIED Requirements

### Requirement: Operator browser preservation
Deployment tools SHALL preserve an already running operator Chrome unless managing the explicitly selected browser service is intended.

#### Scenario: Manual Chrome owns CDP
- **WHEN** Chrome was started manually on port 9339
- **THEN** the documented deployment omits browser management and uses that existing session

### Requirement: Operational limits
Deployment documentation SHALL state that the host, network, user services and graphical Chrome must remain available and a Quick Tunnel is not durable cloud hosting.

#### Scenario: Acceptance evidence
- **WHEN** a public smoke check succeeds
- **THEN** its report does not promise uptime or native Telegram phone-client behavior


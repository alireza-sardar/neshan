## MODIFIED Requirements

### Requirement: Explicit unsupported capabilities
Live refresh and package quotation SHALL be reported unsupported where a provider has not implemented them. Supported Tahagasht quotes SHALL be limited to observed online source configurations and validated date/party constraints; coverage SHALL distinguish these from unsupported static packages and unobserved flows.

#### Scenario: Tahagasht package quote
- **WHEN** an exact package quote is requested from Tahagasht for a package without an implemented source configuration
- **THEN** status unsupported is returned rather than a fabricated quote

#### Scenario: Supported Tahagasht online quote
- **WHEN** a configured online tour is requested with supported explicit dates and travelers
- **THEN** its provider quote hook uses the observed bounded source flow and reports available, unavailable, partial or failed evidence honestly

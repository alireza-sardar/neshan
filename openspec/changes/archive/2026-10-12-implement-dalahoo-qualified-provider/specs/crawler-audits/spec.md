## MODIFIED Requirements

### Requirement: Sanitized capture
Audit outputs SHALL redact private browser/request identity and mark unavailable bodies, capped content and unknown timing as limitations. Dalahoo diagnostic card/season links, form actions and select values SHALL use an explicit public allowlist before persistence. Dalahoo browser document navigation and redirects SHALL reject out-of-scope URLs before sending the document request.

#### Scenario: Sensitive request capture
- **WHEN** HAR evidence includes an authenticated source request
- **THEN** credentials and private identity are not retained in exported audit evidence

#### Scenario: Unexpected link or select value
- **WHEN** Dalahoo diagnostics encounter an account URL, unrecognized query/value or credential-bearing control
- **THEN** the diagnostic omits that value before writing evidence

#### Scenario: Out-of-scope redirect
- **WHEN** a Dalahoo navigation redirects to an unapproved document
- **THEN** the browser interceptor aborts it before the document request leaves the browser

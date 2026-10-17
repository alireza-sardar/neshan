# crawler-audits Specification

## Purpose

Produce reproducible sanitized evidence for protocol behavior, state integrity and bounded acceptance.
## Requirements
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

### Requirement: Agency observation through known-profile CDP
Implementation of every new agency crawler and debugging of an agency crawler SHALL use Playwright attached through the configured loopback CDP port to the existing operator Chrome with its known project profile for direct DOM/rendered-state observation, traffic auditing and inspection of website-used internal APIs relevant to the work. This observation SHALL preserve the operator profile, existing tabs and shared browser lane, and record sanitized dated scope, relevant request/response semantics, pagination/session dependencies, failures and limitations before claiming the affected behavior verified.

#### Scenario: New agency investigation
- **WHEN** an agency crawler is implemented for a previously unsupported website
- **THEN** the developer observes its relevant DOM and website traffic/internal APIs through the known-profile Playwright/CDP session and records evidence for collection and normalization decisions

#### Scenario: Source behavior debugging
- **WHEN** an existing agency crawler's selectors, pagination, extraction or API behavior is debugged
- **THEN** the affected source behavior is directly observed through the same known-profile Playwright/CDP strategy and compared with the crawler's output and regression fixtures

#### Scenario: Required session unavailable
- **WHEN** the configured operator session is unavailable or the shared browser lane is occupied
- **THEN** the required observation is reported as pending, the affected change remains active and operator work is preserved without launching a substitute profile or claiming fixture-only checks satisfy the live observation

#### Scenario: Browser-dependent source API
- **WHEN** an observed website API depends on browser session state
- **THEN** that dependency and any required browser fallback are documented while credentials, cookies and private request identity remain excluded from retained evidence


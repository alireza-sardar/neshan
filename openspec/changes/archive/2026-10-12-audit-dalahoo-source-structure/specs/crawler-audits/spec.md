## MODIFIED Requirements

### Requirement: Evidence limitations
Audit reports SHALL retain observation date, scope, budgets, failures and deferred checks without converting sample success into provider-wide guarantees.

#### Scenario: Shared lane occupied
- **WHEN** a planned live audit encounters an active crawl
- **THEN** the live check is deferred/reported and the existing crawl remains untouched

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

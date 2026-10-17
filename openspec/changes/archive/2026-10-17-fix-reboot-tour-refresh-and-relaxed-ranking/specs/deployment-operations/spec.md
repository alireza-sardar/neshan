## MODIFIED Requirements

### Requirement: Scheduled current tour refresh
Tour refresh SHALL run on a reboot-safe configured six-hour user timer, including a prompt post-boot or missed-calendar activation, defer while Maps jobs are active, and refresh each enabled agency with a bounded source-specific command. The refresh SHALL retain its single-instance guard. The Dalahoo step SHALL refresh every primary-listed candidate within its configured budget, reuse valid detail and sitemap captures, and SHALL report incomplete listed-candidate coverage or exhausted budgets as failure. One agency's failure SHALL be reported without preventing another agency's refresh; stale offers SHALL age out under the catalog's eligibility rule.

#### Scenario: Maps job active
- **WHEN** the timer fires during an active Maps search
- **THEN** refresh defers without interrupting that job

#### Scenario: Refresh fails
- **WHEN** the source refresh cannot complete
- **THEN** raw archives remain and public stale listings age out after 24 hours

#### Scenario: One agency fails
- **WHEN** Arand, Dalahoo or Tahagasht refresh fails while another enabled agency succeeds
- **THEN** the successful agency persists its new facts, the failed agency is reported, and the timer reports a partial failure

#### Scenario: Dalahoo listed cohort refresh
- **WHEN** Dalahoo is enabled and its primary listings return within the configured work budget
- **THEN** the timer checks each listed candidate's owned detail evidence and updates its normalized current-offer facts without collecting historical sitemap-only trip details

#### Scenario: Dalahoo bounded refresh is incomplete
- **WHEN** the listed cohort exceeds the candidate, request or time budget, or a candidate fails
- **THEN** the Dalahoo step reports failure and does not claim complete current-offer coverage

#### Scenario: Host reboots after the last refresh
- **WHEN** the user timer is activated after boot or a calendar run was missed while the host was off
- **THEN** a bounded refresh is scheduled promptly instead of waiting another six hours from activation

## ADDED Requirements

### Requirement: Gated bounded Alibaba refresh
The scheduled Tours refresh SHALL run Alibaba only when its registry gate is enabled. It SHALL use the provider's reviewed current group cohort and exact source-listed date + stay-length scopes across the reviewed routes for the complete 30-day horizon, using the evidenced two-adult party. It SHALL shard those scopes across four six-hour runs so every published scope receives positive completed evidence within 24 hours. It SHALL remain single-flight, paced at no less than 0.9 seconds between requests, and bounded to 300 requests, 1200 seconds, 4 MiB per response and 96 MiB decoded bytes. Completed empty windows SHALL remain distinct from failed or incomplete windows, and all public eligibility SHALL remain subject to the 24-hour freshness ceiling.

#### Scenario: Alibaba gate is off
- **WHEN** `ALIBABA_TOURS_ENABLED` is absent or not `1`
- **THEN** the scheduled refresh does not invoke the Alibaba provider

#### Scenario: Alibaba scheduled cohort succeeds
- **WHEN** the gate is enabled and every reviewed group/package source unit completes within the bounds
- **THEN** the scheduler reports Alibaba refreshed and the crawler persists the current and rejected evidence independently

#### Scenario: Alibaba window fails
- **WHEN** any planned route/date window drifts, fails or remains incomplete
- **THEN** the scheduler reports Alibaba source failure without preventing other agency refreshes or turning the failed window into empty availability

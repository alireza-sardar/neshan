## ADDED Requirements

### Requirement: Gated bounded Alibaba refresh
The scheduled Tours refresh SHALL run Alibaba only when its registry gate is enabled. It SHALL use the provider's reviewed current group cohort and six exact rolling package windows: four nights departing 14 and 28 days ahead for Isfahan–Kish, Tehran–Istanbul and Tehran–Dubai, using the observed two-adult party. It SHALL remain single-flight, paced at no less than 0.9 seconds between requests, and bounded to 160 requests and 600 seconds. Completed empty windows SHALL remain distinct from failed or incomplete windows, and all public eligibility SHALL remain subject to the existing 24-hour freshness ceiling and any shorter source expiry.

#### Scenario: Alibaba gate is off
- **WHEN** `ALIBABA_TOURS_ENABLED` is absent or not `1`
- **THEN** the scheduled refresh does not invoke the Alibaba provider

#### Scenario: Alibaba scheduled cohort succeeds
- **WHEN** the gate is enabled and every reviewed group/package source unit completes within the bounds
- **THEN** the scheduler reports Alibaba refreshed and the crawler persists the current and rejected evidence independently

#### Scenario: Alibaba window fails
- **WHEN** any planned route/date window drifts, fails or remains incomplete
- **THEN** the scheduler reports Alibaba source failure without preventing other agency refreshes or turning the failed window into empty availability

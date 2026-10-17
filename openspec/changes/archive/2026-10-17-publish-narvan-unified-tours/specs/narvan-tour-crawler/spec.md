## ADDED Requirements

### Requirement: Narvan unified Tours adapter
The Narvan registration SHALL expose an agency-owned, source-evidenced search adapter when `NARVAN_TOURS_ENABLED=1` and SHALL remain disabled by default. The adapter SHALL preserve explicit origin and ordered stops, resolve only reviewed destination places and published country/province regions, classify day and group trips from evidenced duration/program facts, and select a comparable base price only from an evidenced per-person adult rate. Unknown geography, charge basis, hotel facts and capacity SHALL remain unknown; registration-channel offers SHALL retain their capacity-confirmation meaning.

#### Scenario: Published domestic place and exact cart basis
- **WHEN** a current Narvan product explicitly visits Kalardasht and its cart rate states a per-person basis
- **THEN** the projection resolves the reviewed Kalardasht city and exposes the per-person amount without inferring any other rate basis

#### Scenario: Telegram registration with unspecified basis
- **WHEN** an eligible Narvan product has a Telegram registration channel and a numeric rate whose traveler basis is unstated
- **THEN** the offer remains eligible with capacity confirmation, but its rate is indicative and noncomparable

#### Scenario: Explicit international country
- **WHEN** a Narvan international product explicitly names Japan in its source-owned title
- **THEN** Japan is a visited destination country and no connecting flight creates an additional stop

#### Scenario: Disabled by default
- **WHEN** `NARVAN_TOURS_ENABLED` is absent or not `1`
- **THEN** Narvan is omitted from unified Tours meta, facets and results even if older projected rows exist

#### Scenario: Bounded current-cohort refresh
- **WHEN** Narvan is enabled and the catalog has a nonempty listed cohort of at most 60 Narvan URLs
- **THEN** the scheduled refresh checks only those URLs plus two aggregate listings under request, time and pacing bounds and reports Narvan status independently

#### Scenario: Refresh seed missing or too large
- **WHEN** Narvan is enabled but its catalog URL cohort is empty or exceeds 60
- **THEN** the refresh reports Narvan failure and does not silently skip or partially renew it, while other agencies continue

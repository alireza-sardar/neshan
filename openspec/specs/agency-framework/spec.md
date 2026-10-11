# agency-framework Specification

## Purpose

Register agency-specific collectors behind shared discovery, normalization and command contracts.
## Requirements
### Requirement: Agency command dispatch
The shared CLI SHALL list registered agencies and forward only each agency's supported command arguments without mutating global argv.

#### Scenario: Unknown agency
- **WHEN** an unregistered agency slug is supplied
- **THEN** an explicit error lists available registration choices

#### Scenario: Command help
- **WHEN** a registered command is invoked with --help
- **THEN** help completes without browser or database collection work

### Requirement: Provider contract validation
Every new agency crawler SHALL inherit `BaseTravelCrawler`, implement its required `agency`, `capabilities`, `discover_tours`, `collect_tour` and `normalize_tour` components, and register its provider through the shared agency registry. Registered providers SHALL supply stable agency/capability identity, discovery, collection and validated normalization, rejecting another agency's references or bundles. Source-specific variations SHALL remain behind this shared contract and use the base crawl orchestration, validation, events and normalization checkpoints.

#### Scenario: Incomplete provider
- **WHEN** a subclass lacks a required abstract method
- **THEN** it cannot be instantiated

#### Scenario: Cross-agency output
- **WHEN** a provider emits a tour for a different agency
- **THEN** validation rejects it

#### Scenario: New agency with different source structure
- **WHEN** a new agency uses different DOM markup or API response fields
- **THEN** its provider implements the shared ABC and maps evidenced source observations to validated shared bundles without replacing the consumer-facing contract

#### Scenario: Provider bypasses the shared ABC
- **WHEN** a registered crawler factory returns an implementation that does not inherit `BaseTravelCrawler`
- **THEN** the shared registry rejects the implementation

### Requirement: Agency archive isolation
Each agency SHALL use its own archive path and accept an explicit database override while preserving the Tahagasht legacy default.

#### Scenario: Alternate data root
- **WHEN** TRAVEL_CRAWL_DATA_DIR is set
- **THEN** agency archives and the shared catalog use their configured separate paths

### Requirement: Resumable normalization events
Imports SHALL emit started/saved/skipped/failed/finished events and retry failed items while skipping unchanged complete input with a matching normalizer version.

#### Scenario: One item failure
- **WHEN** normalization fails for one discovered tour
- **THEN** the failed checkpoint/event is retained and later tours can proceed

#### Scenario: Changed normalizer
- **WHEN** source input is unchanged but normalizer version increases
- **THEN** the bundle is normalized again

### Requirement: Explicit unsupported capabilities
Live refresh and package quotation SHALL be reported unsupported where a provider has not implemented them. Supported Tahagasht quotes SHALL be limited to observed online source configurations and validated date/party constraints; coverage SHALL distinguish these from unsupported static packages and unobserved flows.

#### Scenario: Tahagasht package quote
- **WHEN** an exact package quote is requested from Tahagasht for a package without an implemented source configuration
- **THEN** status unsupported is returned rather than a fabricated quote

#### Scenario: Supported Tahagasht online quote
- **WHEN** a configured online tour is requested with supported explicit dates and travelers
- **THEN** its provider quote hook uses the observed bounded source flow and reports available, unavailable, partial or failed evidence honestly

### Requirement: DOM relationship preservation in onboarding
Agency onboarding guidance SHALL require collectors that parse source HTML or rendered DOM to map and preserve relationships evidenced by meaningful containers, rows, headers and explicit DOM references. Guidance SHALL carry group/member identity, cardinality, source order and provenance through extraction, normalization, persistence and presentation. It SHALL scope values to their evidenced owners, distinguish combinations from alternatives, retain uncertain associations as unknown and require representative relationship regression and source checks. DOM display order alone SHALL NOT establish chronological itinerary order.

#### Scenario: Shared combination rate
- **WHEN** a source card explicitly publishes one hotel combination with shared traveler rates
- **THEN** onboarding instructs the collector to preserve every member, its individual facts and the rate's reference to the whole combination

#### Scenario: Repeated names in different groups
- **WHEN** the same hotel name occurs in different source cards with different companion hotels or rates
- **THEN** guidance requires distinct source group identities and prevents page-wide positional or name-only joins from merging the choices

#### Scenario: Table scope or incomplete group
- **WHEN** a value belongs to an evidenced table header, spanned cell or referenced panel, or a required member cannot be resolved
- **THEN** guidance preserves the demonstrated scope and marks missing or ambiguous associations without assigning a neighboring or global value

#### Scenario: Source order and verification
- **WHEN** DOM extraction is accepted for a new provider
- **THEN** guidance requires checking complete memberships, ordering and associations against scoped source observations and fixtures, while treating display order as travel order only when the source establishes it


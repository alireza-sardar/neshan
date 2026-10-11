# hipersia-archive Specification

## Purpose
Collect scoped public Hipersia tours with bounded resumable requests, private source evidence and source-faithful shared normalization.
## Requirements
### Requirement: Hipersia scoped public tour discovery
The Hipersia provider SHALL discover tour cards from the native outbound and inbound Iran tour lists, deduplicate numeric service identities, reject non-agency/non-tour scope, and report selected-list completeness separately from site-wide coverage. Declared totals, observed pagination, cycles, limits and failures SHALL determine complete, partial or unknown status.

#### Scenario: Navigation includes visas
- **WHEN** a tour list contains visa links in navigation or related content
- **THEN** only actual tour-list cards are admitted to discovery

#### Scenario: Incomplete inventory
- **WHEN** the declared total exceeds collected unique cards or a page fails or a budget interrupts collection
- **THEN** coverage remains partial or unknown and archived details are retained

### Requirement: Hipersia bounded resumable archive
The provider SHALL use bounded paced pooled requests for verified public HTML, obey public robots rules, and incrementally store sanitized immutable evidence and retryable detail checkpoints in an isolated private archive. Resume SHALL reuse successful details unless explicit refresh is requested. Status and integrity verification SHALL be read-only.

#### Scenario: Detail failure and resume
- **WHEN** one detail fails after other details have been saved
- **THEN** successful snapshots survive, the failed detail remains retryable and resume skips completed details

#### Scenario: Sensitive irrelevant content
- **WHEN** source HTML includes scripts, form/session data or bank-account tables
- **THEN** those fields are excluded from retained public tour snapshots and exports

#### Scenario: Corrupt snapshot
- **WHEN** an archived snapshot no longer matches its stored content checksum
- **THEN** verification reports failure rather than certifying the archive

### Requirement: Hipersia shared provider integration
Hipersia SHALL inherit BaseTravelCrawler, register through the shared registry, use base orchestration and normalization checkpoints, and emit validated source-associated common bundles. Supported crawl, status, verify and normalization commands SHALL expose help without collection. Exact live package quotes and unobserved inventory SHALL remain explicitly unsupported.

#### Scenario: Unchanged offline import
- **WHEN** archived input and normalizer version match a complete normalization checkpoint
- **THEN** the base import emits skipped events without live requests

#### Scenario: Unsupported quote
- **WHEN** an exact date-and-party Hipersia quote is requested
- **THEN** status unsupported is returned with the original request retained

### Requirement: Hipersia source-fidelity normalization
Normalization SHALL retain separate mixed-currency amounts, original units, unknown prices and unlabeled rate alternatives; preserve explicit dates without supplying missing years; preserve ordered published programs and explicitly evidenced stays, origins, accommodation, services and policies with field provenance and unmapped public text.

#### Scenario: Mixed price alternatives
- **WHEN** a detail publishes two unlabeled per-person IRR-plus-dollar rows
- **THEN** each row remains a separate offer, its currency components remain separate and no traveler or room type is invented

#### Scenario: Historical and yearless schedules
- **WHEN** a listed tour publishes a past year-qualified schedule or a yearless date
- **THEN** the past date stays historical and the yearless date remains without a fabricated Gregorian year

#### Scenario: Itinerary stops
- **WHEN** daily programs explicitly identify ordered overnight locations
- **THEN** every evidenced stay remains in source order and flight layovers are not appended

#### Scenario: Listing is not inventory
- **WHEN** a product appears in a native list without qualified fresh inventory evidence
- **THEN** publication is recorded separately, capacity stays unknown and availability requires confirmation


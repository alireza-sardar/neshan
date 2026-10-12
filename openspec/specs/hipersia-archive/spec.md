# hipersia-archive Specification

## Purpose
Retain the retired Hipersia collector, private source evidence and source-faithful normalization for historical review without active agency registration or collection.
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
The provider SHALL use bounded paced pooled requests for verified public HTML, obey public robots rules, and incrementally store sanitized immutable evidence and retryable detail checkpoints in an isolated private archive. Resume SHALL reuse successful details and complete discovery unless explicit refresh is requested. Status and integrity verification SHALL be read-only. Collection SHALL lazily own and close its client and tasks, validate initial URLs and redirects, and enforce explicit response-byte, decoded HTML complexity, connection, worker, pending frontier, pagination, request and overall-time limits. Budget-interrupted work SHALL remain resumable with partial status. Discovery refresh SHALL stage validated inventories before atomically replacing membership; unexpected markup or failed requests SHALL NOT be recorded as successful empty inventories. Parser-version/checksum checkpoints SHALL permit selective offline extraction independently of immutable captures and normalization checkpoints.

#### Scenario: Detail failure and resume
- **WHEN** one detail fails after other details have been saved
- **THEN** successful snapshots survive, the failed detail remains retryable and resume skips completed details

#### Scenario: Sensitive irrelevant content
- **WHEN** source HTML includes scripts, form/session data or bank-account tables
- **THEN** those fields are excluded from retained public tour snapshots and exports

#### Scenario: Corrupt snapshot
- **WHEN** an archived snapshot no longer matches its stored content checksum
- **THEN** verification reports failure rather than certifying the archive

#### Scenario: Interrupted staged refresh
- **WHEN** discovery fails, drifts or reaches a request, time or frontier budget during refresh
- **THEN** previous committed membership is preserved and saved page work remains retryable without claiming complete coverage

#### Scenario: Recognized empty inventory
- **WHEN** a recognized native listing explicitly reports zero cards and has no malformed candidate cards
- **THEN** it may commit an empty inventory, while missing or ambiguous markup remains failed or partial

#### Scenario: Offline parser upgrade
- **WHEN** the parser version changes for saved public evidence
- **THEN** extraction is selectively recomputed without HTTP or Chrome and original capture checksums and observation times remain intact

#### Scenario: Idle and cancelled lifecycle
- **WHEN** a resume needs no upstream work or collection is cancelled or timed out
- **THEN** idle access creates no HTTP client and interruption closes owned clients and joins owned workers while retaining resumable checkpoints

### Requirement: Hipersia shared provider integration
The retained Hipersia implementation SHALL continue to inherit BaseTravelCrawler, use base orchestration and normalization checkpoints for historical offline replay, and emit validated source-associated common bundles when invoked directly by archival tests. Hipersia SHALL NOT be registered as an active agency or be accessible through shared crawler, catalog import or provider quotation entrypoints. The direct Hipersia crawl and normalization command entrypoints SHALL reject execution before HTTP collection or catalog writes; direct status and integrity verification SHALL remain read-only. Exact live package quotes and unobserved inventory SHALL remain explicitly unsupported.

#### Scenario: Unchanged offline import
- **WHEN** archived input and normalizer version match a complete normalization checkpoint in an isolated historical replay
- **THEN** the retained base implementation emits skipped events without live requests

#### Scenario: Unsupported quote
- **WHEN** an exact date-and-party Hipersia quote is requested directly from the retained provider
- **THEN** status unsupported is returned with the original request retained

#### Scenario: Retired shared entrypoints
- **WHEN** Hipersia is listed, dispatched, imported or quoted through shared active-agency interfaces
- **THEN** it is absent from the listing or rejected as unregistered before a collection, import or provider quote starts

#### Scenario: Historical direct commands
- **WHEN** the direct Hipersia command entrypoint receives crawl or normalize
- **THEN** it reports retirement without opening HTTP clients, writing an archive or importing a catalog

#### Scenario: Archived evidence inspection
- **WHEN** direct status or verify is invoked on an existing Hipersia archive
- **THEN** it inspects the archive read-only without crawling or normalizing

### Requirement: Hipersia source-fidelity normalization
Normalization SHALL retain separate mixed-currency amounts, original units, unknown prices and unlabeled rate alternatives; preserve explicit dates without supplying missing years; preserve ordered published programs and explicitly evidenced stays, origins, accommodation, services and policies with field provenance and unmapped public text. Extraction SHALL capture meaningful source groups, member identities, parent references, cardinality, order and scoped value ownership before flattening. Normalization, persistence and exports SHALL preserve complete evidenced accommodation combinations and individual member facts, keep repeated labels in different groups distinct, and bind rates or dates only through demonstrated structural ownership or explicit references. Header/span scope SHALL determine price basis; incomplete or ambiguous associations SHALL remain explicit unknown/partial facts without borrowing neighboring or global values. Structural ordinals SHALL remain capture-scoped and DOM display order alone SHALL NOT define travel chronology.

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

#### Scenario: Complete source combinations
- **WHEN** separate evidenced groups repeat a hotel label with different companions and shared rates
- **THEN** each group preserves all ordered members and their individual fields with its own correctly bound rates in persisted and exported output

#### Scenario: Scoped table header and spans
- **WHEN** a rate is owned by an amount-column header, spanned cell or explicit source reference
- **THEN** the demonstrated scope is retained and unrelated headers or labels do not supply the rate's basis or association

#### Scenario: Incomplete or ambiguous ownership
- **WHEN** a member or rate cell is missing, generic or ambiguously associated
- **THEN** raw facts and uncertainty remain visible while no neighboring member, date or price is substituted

#### Scenario: Independent authored programs and conditions
- **WHEN** distinct authored groups publish different programs, dates or condition values
- **THEN** group context is preserved and the collector does not flatten them into one invented chronological itinerary or borrow another group's conditions

### Requirement: Hipersia filter fact ownership
Hipersia normalization SHALL expose source-owned fixed exact departure applicability, duration, origin and transport on the originating offer while retaining alternatives separately. Explicit member meal labels SHALL map to the shared BB/HB/FB/AI/UAI/UI/RO vocabulary only when unambiguous, retaining original labels and unknown unsupported codes. Dates, durations, transport and meals SHALL NOT be borrowed from another source group. Days SHALL NOT supply unstated nights, and windows/on-request/yearless schedules SHALL NOT pass exact-day filters. Source location names SHALL use shared text normalization without invented city/airport codes or bilingual aliases.

#### Scenario: Owned future fixed date
- **WHEN** a rate's authored group or explicit reference owns a year-qualified exact departure
- **THEN** its departure scope is specified and the shared exact-day filter can select that rate without selecting another group's rate

#### Scenario: Owned transport and duration
- **WHEN** two source groups publish different transport, origin or duration facts with their rates
- **THEN** each rate retains its own unambiguous facts and a combined filter cannot borrow the other group's transport or nights

#### Scenario: Member meals and unknowns
- **WHEN** one member publishes an explicit breakfast-only meal label and another has no meal or an unsupported label
- **THEN** only the explicit breakfast-only member maps to BB, unknown codes remain absent with original text retained, and a BB filter cannot assume meals for the other member

#### Scenario: Unbound or imprecise facts
- **WHEN** a price lacks an evidenced group association or its schedule is on-request, yearless or a window
- **THEN** it retains uncertainty rather than passing filters by globally borrowed values or invented exact days

#### Scenario: Duration absent from another authored group
- **WHEN** only one of multiple authored groups states a duration
- **THEN** that duration stays on its owned variant, the product-wide duration remains unknown and another group's offer cannot pass a nights filter using it

### Requirement: Hipersia Tours congruence evidence
The Hipersia audit SHALL report each existing Tours filter and detail field's normalized mapping, source support and unknowns using sanitized saved-record evidence and scoped attached-browser checks. Hipersia SHALL preserve valid grouped fractional monetary amounts as decimal strings, original units/conversion evidence, source price/date ownership and current-only eligibility without enabling the agency. Unlabeled traveler/room prices SHALL NOT become comparable adult double-room rates, and generic published membership SHALL NOT become positive current availability. Unqualified publication timestamps and URLs SHALL remain separately evidenced publication metadata rather than populate current listing check/URL fields.

#### Scenario: Grouped fractional toman amount
- **WHEN** a scoped Hipersia price publishes 1,234.50 toman
- **THEN** its amount is 12345.00 IRR as a decimal string with original text and factor ten retained, while malformed grouping remains unknown

#### Scenario: Published mixed or unspecified rate
- **WHEN** saved Hipersia rates have mixed currencies or lack adult double-room context
- **THEN** the audit reports those components and the comparable price filter remains unsupported for them

#### Scenario: Native listing without current qualification
- **WHEN** a native list publishes a reachable tour without qualifying current availability
- **THEN** the audit retains publication time/URLs separately, currently_offered and listing_checked_at remain unknown, current_listing_urls remains empty and the Mini App gate rejects the record

#### Scenario: Pending onboarding
- **WHEN** the audit is completed with unsupported source facts
- **THEN** the report identifies the limitations and explicit code/spec/deployment prerequisites for a later owner-approved enablement without changing Tahagasht UI behavior


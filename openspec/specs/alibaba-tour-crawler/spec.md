# alibaba-tour-crawler Specification

## Purpose
TBD - created by archiving change build-alibaba-dated-tours. Update Purpose after archive.
## Requirements
### Requirement: Bounded source discovery and capture
The Alibaba provider SHALL inherit BaseTravelCrawler, register lazily and capture public dated hotel-package and group-tour evidence using pooled paced bounded HTTP with resumable private archive checkpoints. Its owner-approved crawl scope is the agency site regardless of robots.txt; robots.txt is not a gate. It SHALL reconcile the default sitemap graph and primary listing seeds and report partial or failed coverage honestly.

#### Scenario: Interrupted discovery
- **WHEN** a request or time budget interrupts a discovery frontier
- **THEN** completed observations persist and pending work remains resumable without certifying complete coverage

#### Scenario: Failed or empty search
- **WHEN** a route search fails or returns zero hotel results for an explicit date window
- **THEN** the failure remains distinguishable from a successful empty window and neither certifies other dates or routes

#### Scenario: Timetable-driven rolling production cohort
- **WHEN** the enabled scheduled refresh runs
- **THEN** it derives bounded source-owned stay lengths from each exact route's no-date `availableSearchDetail.nights`, anonymous exact calendar pairs and no-price timetable `accommodationNights`, selects the next persisted date + stay-length shard across every reviewed exact route, refreshes that run's assigned source calendars/timetables and uses other successful checkpoints only while they remain under 24 hours old
- **AND** four six-hour runs attempt every valid `hasAnyAvailableItem=true` check-in and stay length in the complete 30-day publication horizon within the documented single-flight request/byte/time/pacing bounds
- **AND** a merely searchable date without positive available inventory remains archive evidence rather than a published offer
- **AND** date + stay-length scopes not refreshed by a completed positive result within 24 hours leave publication
- **AND** the request cap accommodates a due group refresh plus the largest measured package shard without truncating either cohort

#### Scenario: Route-specific stay lengths
- **WHEN** two reviewed routes or two available choices on one route publish different positive accommodation-night values
- **THEN** the provider searches each distinct source-published value with the reviewed two-adult party instead of forcing a shared four-night stay
- **AND** it never merges prices from different stay lengths into one route + hotel product

#### Scenario: Invalid timetable placeholder
- **WHEN** a timetable row claims available inventory but has zero accommodation nights, zero price or an invalid check-in/checkout pair
- **THEN** it remains archived with an explicit rejection reason and SHALL NOT trigger or publish a hotel-result window

#### Scenario: Date-result diagnostics
- **WHEN** a positively qualified timetable row is submitted to chunk search and result polling
- **THEN** its checkpoint records the exact sanitized date/night/room scope, chunk `hasResult`, poll completion/result state and any bounded failure code
- **AND** an empty or failed result remains attributable to that exact route/date rather than being reported as an unexplained route-wide absence

#### Scenario: Contradictory result flag with owned rows
- **WHEN** a finished result publishes nonempty `plpItems` and a matching positive result count while `hasResult=false`
- **THEN** the provider retains the contradictory flag as provenance and processes the reconciled source rows
- **AND** a finished response with zero rows and zero result count remains an evidenced empty window

#### Scenario: Forced date is empty but route has availability
- **WHEN** an arbitrary searched date returns no result but the source default search or timetable lists other searchable available dates
- **THEN** the provider records that window as empty without classifying the route itself as empty

#### Scenario: Result item rejected during extraction
- **WHEN** one source hotel row lacks a required selection, hotel identity, room group or usable per-person amount
- **THEN** the provider retains an explicit rejection reason and reconciles accepted plus rejected rows with the source result count

#### Scenario: Historical window members cannot re-enter the current catalog
- **WHEN** a later completed search window no longer contains a previously archived hotel row
- **THEN** that row SHALL remain available as historical archive evidence
- **AND** current catalog discovery SHALL use only the exact member identifiers owned by completed windows observed within 24 hours and inside the publication horizon

#### Scenario: Public all-group listing membership
- **WHEN** the provider refreshes Alibaba group tours
- **THEN** it derives the future-date filter from the run clock, applies no position or capacity exclusion to discovery, and fetches every page advertised by the API pagination metadata
- **AND** source rows excluded from current publication remain archived with classifier reasons

#### Scenario: Structured group origin evidence
- **WHEN** a group detail explicitly publishes a departure place as `از X`, names Imam Khomeini or Mehrabad airport, or publishes a closed `X - … - X` route in its transport field
- **THEN** the provider maps that explicit source place to the exact origin city and retains the owning phrase and field path as provenance
- **AND** an isolated return-to-city phrase SHALL NOT establish the origin

#### Scenario: Rejected group semantic re-audit
- **WHEN** a listed future group tour is about to be rejected for unknown origin, accommodation ownership or ordered stops
- **THEN** its structured tables, transport description, stay description and owned day program are evaluated with reviewed deterministic rules before the unknown reason is assigned
- **AND** missing or ambiguous evidence remains unknown without borrowing from another tour or inferring from its title

### Requirement: Source-owned dated normalization
The provider SHALL emit validated NormalizedTourBundles preserving exact origins, authored ordered visits, offer-owned hotels and dates, traveler price basis, decimal strings and separate source currencies. Missing or conflicting facts SHALL remain explicit and unsupported live quotes SHALL stay unsupported.

#### Scenario: Mixed-currency group fare
- **WHEN** a date and occupancy row contains an IRR component and a USD component
- **THEN** both components remain attached to that same choice without conversion, summation across currencies or a fabricated comparable total

#### Scenario: Occupancy choices remain distinguishable
- **WHEN** two offers own the same departure but different source rate labels such as adult double and adult single
- **THEN** each offer exposes that source label to search detail and no hotel, board or other difference is invented

#### Scenario: Hotel result ownership
- **WHEN** two hotel-result rows share a dated route search
- **THEN** each rate remains attached to its own hotel and exact date/party scope without copying neighboring flight or room details

#### Scenario: Hotel package product grouping
- **WHEN** retained rows share the same exact route, source hotel identity and stay duration across dates or searched room parties
- **THEN** normalization emits one product with separate source-owned departures, accommodation choices and offers, while rows with a different hotel or stay duration remain separate products and every raw row remains in the archive

#### Scenario: Search representative and detail options
- **WHEN** a grouped hotel package has multiple current date or room choices
- **THEN** search emits one route + hotel + stay result whose indexed dates cover every eligible choice and whose price is a truthful same-currency starting price, while detail exposes each choice through the generic option picker

#### Scenario: Offline repair
- **WHEN** archive normalization runs including force mode
- **THEN** it performs zero network requests and missing required capture blocks report recapture_required

#### Scenario: Bounded normalization work
- **WHEN** a refresh normalizes a retained multi-date hotel cohort
- **THEN** it validates and writes one catalog bundle per route + hotel + stay group rather than replacing the same product once per source row

#### Scenario: Bounded catalog transaction batches
- **WHEN** Alibaba writes a large validated grouped cohort through the shared base orchestration
- **THEN** catalog mutations commit in bounded batches and use indexed ownership keys for product replacement, avoiding one durable transaction or a full child-table scan per product
- **AND** a crash can lose at most the configured batch of rebuildable normalized catalog writes while the incrementally persisted source archive remains intact

#### Scenario: Semantic rate label
- **WHEN** a hotel result supplies a source field such as `personPrice` for an evidenced two-adult search
- **THEN** the customer-facing rate label describes the meaning and party in Persian without exposing the source API key, while the raw field remains available in provenance

#### Scenario: Canonical package place names
- **WHEN** a source destination label includes a parenthetical country suffix and resolves to a canonical destination such as `استانبول`
- **THEN** the normalized package title and route use the canonical place name while archived raw evidence retains the exact source label

#### Scenario: Non-guaranteed momentary hotel price
- **WHEN** a package result explicitly supplies `isPriceGuaranteed=false`
- **THEN** its normalized price is indicative, labelled as a changeable momentary per-person observation, retains the observation/result-cache-expiry provenance and is never described as firm
- **AND** the observed amount may remain visible only within the 24-hour offer-evidence window with its observation time and source confirmation path

#### Scenario: Explicit guaranteed hotel price
- **WHEN** a package result explicitly supplies `isPriceGuaranteed=true`
- **THEN** the normalized price may be exact while preserving the source guarantee evidence

### Requirement: Positive current-offer classification
Only positively evidenced future dated offers observed within 24 hours with an enabled matching booking path or verified API availability SHALL qualify. Sold-out, disabled, past, stale, failed and uncertain choices SHALL remain noncurrent with archived reasons. A short-lived search-result cache expiry SHALL remain price provenance and SHALL NOT shorten the 24-hour offer-evidence lifetime or trigger sub-hour collection.

#### Scenario: Reachable route shell
- **WHEN** only a route page, sitemap membership or old price exists
- **THEN** no current offer is published from that evidence

#### Scenario: Date-specific negative override
- **WHEN** one dated choice is sold out or expired and a sibling choice is future and enabled
- **THEN** only the independently positive sibling can qualify

#### Scenario: Group capacity is classified after capture
- **WHEN** a captured group tour or one of its dated choices has explicit zero capacity
- **THEN** that choice is retained as sold out with an explicit reason rather than hidden by the listing query
- **AND** a sibling future date with positive capacity and populated prices may qualify independently

### Requirement: Gated agency-neutral preview
The provider SHALL supply a reviewed Persian display name and agency-owned search adapter with honest filter support. ALIBABA_TOURS_ENABLED SHALL default off. Integration verification SHALL use a private staged catalog and the existing generic unified Tours UI without production mutations.

#### Scenario: Default gate
- **WHEN** the enablement variable is absent
- **THEN** Alibaba is registered for crawler commands but absent from enabled Tours providers

#### Scenario: Private enabled projection
- **WHEN** the gate is enabled for a staged catalog containing qualified bundles
- **THEN** unified search, places and detail expose only eligible offer-owned facts and preserve other agencies' behavior


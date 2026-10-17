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

### Requirement: Source qualification before agency onboarding
Before implementing or registering a new agency provider for the Tours experience, onboarding SHALL audit representative active listing, detail and booking templates against the requested product and filter fields. The audit SHALL record source evidence and supported/unknown/conflicting status for stable tour identity, exact origin, end and complete source-published ordered intermediate stops, duration and travel timing, transport legs/modes, accommodation for overnight packages, price amount/currency/basis/inclusions, and current-offer evidence. An unknown traveler basis MAY remain explicit on an indicative, noncomparable price when the other positive tour facts qualify. The agency SHALL be accepted only for a scope whose mandatory facts and freshness can be evidenced; otherwise onboarding SHALL narrow the scope or decline the source without inventing facts or a completeness score. A declared agency registration channel plus an owned CTA and fresh positive per-tour listing/status/timing evidence SHALL be evaluated as an equivalent booking signal requiring capacity confirmation; a generic contact link alone SHALL remain insufficient. Audits SHALL distinguish absent source claims from parser omissions and evaluate charge basis through evidenced commerce semantics.

#### Scenario: Narrative tour with missing commercial facts
- **WHEN** a page describes a route, hotel names and transport but provides no qualifying active departure or selectable travel time and no coherent source-owned package price
- **THEN** the audit records the useful narrative facts while declining that page or template for the bookable Tours scope

#### Scenario: Day trip without accommodation
- **WHEN** a current one-day tour does not include an overnight stay
- **THEN** accommodation is marked not applicable rather than fabricated or used as a reason to reject the otherwise evidenced day-trip scope

#### Scenario: Partial agency coverage
- **WHEN** one source template has reliable current dates, routes and prices but another template lacks them
- **THEN** onboarding can accept only the evidenced template with explicit coverage counts and leaves the unsupported template out of active publication

#### Scenario: Registration versus generic contact
- **WHEN** a source explicitly declares tour registration through a channel and the same future in-stock tour has its own action to that channel
- **THEN** onboarding assesses it as a positive registration signal with unconfirmed capacity; a footer link by itself does not qualify another tour

### Requirement: Narrative source relationship extraction
Agency onboarding SHALL inspect and evaluate source prose, section headings, bullet lists, daily programs and relevant links as well as HTML tables and JSON. The implementation SHALL derive fields from explicit textual claims and their section/package/day ownership, retain original text and provenance, distinguish included services from optional costs and substitutes, and preserve ordered travel facts when the text establishes chronology. The developer LLM SHALL actively interpret representative unstructured source sections, define their field ownership and evaluate candidate eligibility before implementing extraction. Reviews SHALL distinguish absent or contradictory source evidence from unimplemented normalization and unreviewed candidates, account for requested listing/template coverage, and retain traceable semantic decisions. Ambiguous, contradictory or unstated values SHALL remain unknown or conflicted; a developer LLM's reading SHALL be converted into reproducible bounded extraction rules and source fixtures rather than unsupported runtime inference. Implementations SHALL parse explicit outward origins and ordered visit claims before marking them unknown. Whole-program hash locks SHALL NOT be the default eligibility gate; phrase-scoped evidence, change detection and ambiguity review SHALL preserve unaffected facts.

#### Scenario: China narrative groups
- **WHEN** source text explicitly states nine days/eight nights, four nights in Beijing at a named four-star hotel, four nights in Shanghai at another named four-star hotel, and a numbered day program
- **THEN** the duration, stays and evidenced day/stop order are retained with their source sections, without assigning an unstated departure date, hotel-bound rate or exact airline itinerary

#### Scenario: Conflicting airfare statements
- **WHEN** one section says airfare is additional and another lists round-trip flights among services
- **THEN** the raw claims and conflict are preserved and no complete package-price or inclusion claim is inferred

#### Scenario: Narrative alternatives and vague mode
- **WHEN** text says a named hotel may be replaced by a similar class or refers only to a tourist vehicle
- **THEN** the hotel is recorded as provisional and the unspecified vehicle mode remains unknown

#### Scenario: Parser gap is not source unavailability
- **WHEN** a listed candidate has explicit daily travel and lodging prose but extraction has not interpreted it
- **THEN** the developer LLM reviews those claims and records supported fields or a pending implementation decision rather than asserting that the source tour is unavailable

#### Scenario: Requested domestic listing coverage
- **WHEN** a listing contains multiple executions and distinct overnight programs
- **THEN** onboarding accounts for inspected and unreviewed candidates and interprets distinct relevant templates before claiming completed requested coverage

#### Scenario: Independent narrative edit
- **WHEN** a day program changes descriptive copy but retains explicit departure and visit phrases
- **THEN** those facts remain usable with their own evidence, while real contradictions remain pending review

### Requirement: Primary tour seed discovery during onboarding
Agency implementers SHALL discover and verify the primary tour listing/category entry points for the requested source scope through the source's navigation and scoped operator-CDP observations of rendered controls and relevant requests. Owner-provided detail URLs SHALL be treated as examples rather than a complete seed inventory. Onboarding SHALL record sanitized seed URLs, source labels/scope, discovery provenance and observation time, membership source, pagination/termination semantics, overlaps and included/excluded/pending coverage. Published links and observed requests SHALL establish seed parameters; guessed query values, sitemap entries and generic navigation links SHALL NOT prove current-offer membership. Listing discovery coverage SHALL be reported separately from detail interpretation, normalization and current-offer qualification. Implementers SHALL check the default `/sitemap.xml` and `/robots.txt` Sitemap declarations, use declared sitemaps when the default is absent or invalid, and explore the full discovered in-scope sitemap graph including index children and URL sets. Exploration SHALL deduplicate maps and URLs, detect cycles, preserve provenance, classify URL families and reconcile tour candidates with primary listings using bounded resumable collection. Unvisited or failed maps SHALL remain pending/partial, and unavailable sitemaps SHALL be reported explicitly. Complete sitemap exploration SHALL NOT assert that the source indexed every page or that indexed pages are current; sitemap-only candidates SHALL undergo source qualification, and sitemap omission SHALL NOT invalidate independent positive current-offer evidence.

#### Scenario: Owner supplies one detail example
- **WHEN** the owner supplies a tour detail URL while requesting an agency crawler
- **THEN** the implementer investigates the source's primary listing families and records the verified seeds and their scope before claiming discovery completeness

#### Scenario: Multiple primary listing families
- **WHEN** source navigation exposes separate primary tour categories within the requested scope
- **THEN** the implementer accounts for each category, retains membership provenance through deduplication and explicitly reports any omitted or pending category

#### Scenario: Bounded or failed listing exploration
- **WHEN** a seed has unvisited pagination, an unobserved control or failed collection
- **THEN** discovery is reported partial or pending and neither seed discovery nor a bounded detail sample establishes all current tours

#### Scenario: Default sitemap absent
- **WHEN** `/sitemap.xml` is missing or invalid and robots.txt declares another public source-owned sitemap
- **THEN** the implementer follows the declared sitemap and its in-scope children, retaining discovery provenance rather than concluding that no sitemap or tours exist

#### Scenario: Multiple roots and nested indexes
- **WHEN** robots declarations and a default sitemap expose multiple roots or indexes with overlapping child maps and URLs
- **THEN** the implementer accounts for every reachable in-scope map, detects cycles, deduplicates candidates and reports per-family coverage with bounded resumable collection

#### Scenario: Interrupted sitemap traversal
- **WHEN** a child map fails or the exploration budget ends with maps pending
- **THEN** the unresolved frontier remains resumable and sitemap coverage stays partial rather than a completed empty discovery

#### Scenario: Sitemap and current listings differ
- **WHEN** a sitemap contains an old tour absent from current listings or omits an independently qualifying current offer
- **THEN** source qualification decides current publication, retaining both discovery provenances without using sitemap presence, lastmod or omission as availability evidence

#### Scenario: No accessible sitemap
- **WHEN** neither the default sitemap nor robots declarations yields an accessible valid sitemap
- **THEN** the implementer records the limitation and continues primary listing investigation without claiming full sitemap coverage or no tours

### Requirement: Search filter capability manifests
Providers SHALL declare honest evidence levels for origin_city, destination, dates, duration, price, stars, meal_plan, transport and availability, plus live_quote support. Partial capability SHALL NOT fabricate missing offer fields or suppress evidenced values. Per-offer quotation support SHALL require an implemented source configuration.

#### Scenario: Unsupported live quote
- **WHEN** Dalahoo appears in unified search
- **THEN** its capability reports live_quote false and no quote is fabricated

#### Scenario: Partial origin coverage
- **WHEN** only some provider origins resolve to evidenced cities
- **THEN** the provider advertises partial origin_city capability and unresolved offers retain null cities

### Requirement: Shared Tours integration handoff
After a registered agency provider emits validated normalized bundles, project agency guidance SHALL route app integration to a shared offer-level workflow. The shared registry SHALL carry its reviewed Persian Tours name, enabled state, adapter reference and display order; onboarding a normal Tours provider SHALL require no shared projection, reader or UI edits. The workflow SHALL map source-evidenced fields and unknowns into the existing Tours contract, preserve offer-owned origins and ordered stops, declare filter and quotation capabilities, enforce positive current-offer eligibility, and verify the agency through the common UI without agency-specific presentation code. It SHALL require a per-filter congruence and geography report, contract and matching regressions, resource measurements, guarded projection/version rollout and a controller-approved deployment handoff.

#### Scenario: New provider ready for Tours
- **WHEN** a new crawler is registered and produces validated `NormalizedTourBundle` records
- **THEN** onboarding uses the shared integration workflow before describing that agency as available in unified Tours

#### Scenario: Source field missing or ambiguous
- **WHEN** an offer lacks evidenced city, schedule, rate, hotel ownership or availability
- **THEN** integration keeps that field unknown, reports the gap and does not invent a value to satisfy a filter or card

#### Scenario: Unified UI integration
- **WHEN** an agency enters the v2 catalog with a Persian name and capability manifest
- **THEN** its agency filter, facets, offer cards and detail are verified in the common UI without agency-specific UI branching

#### Scenario: Projection or agency failure
- **WHEN** a changed projection is incompatible or one agency refresh fails
- **THEN** the workflow requires a versioned rebuild or typed warning path, preserves other eligible agencies and defers publication until the guarded rollout checks pass

#### Scenario: Registry-only Tours onboarding
- **WHEN** a validated provider is registered with Tours metadata and an agency-owned search adapter
- **THEN** the common projection and UI discover it without adding its slug or name to shared agency lists


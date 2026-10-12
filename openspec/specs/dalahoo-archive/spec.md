# dalahoo-archive Specification

## Purpose

Collect and qualify Dalahoo public fixed departures with bounded resources and source-owned relationships.
## Requirements
### Requirement: Dalahoo shared provider and resumable collection
The Dalahoo provider SHALL inherit BaseTravelCrawler and use its validated bundle orchestration and checkpoints. It SHALL collect anonymous scoped public HTTP HTML, robots and sitemap XML using bounded pooled requests, decoded sizes, parser complexity, pacing, runtime and persisted discovery, with separate raw archive and normalized catalog. Identity and help SHALL perform no collection; live quotes SHALL remain unsupported.

#### Scenario: Cutoff and resume
- **WHEN** a budget interrupts detail collection
- **THEN** completed raw units remain reusable and pending units are retained for a subsequent bounded run

#### Scenario: Incomplete discovery
- **WHEN** a listing fails or its expected markup is absent
- **THEN** old observations remain retained without certifying a successful empty or newly current membership

### Requirement: Dalahoo source ownership and fidelity
Normalization SHALL preserve dated trip IDs, original source text/calendar/unit, meaningful section and row ownership, ordered programs and explicit stops. Daily program display text SHALL retain source-owned narrative, icon-adjacent labels and other fragments in separate ordered lines when the DOM distinguishes them; a decorative equals sign immediately following an icon SHALL remain in original evidence but SHALL NOT become narrative punctuation. Fixed hotel group rates SHALL bind every member of the same complete group, retaining individual city/nights/stars and display order separately from travel chronology. The developer LLM SHALL interpret distinct observed daily narratives into traceable day-owned routes and applicable stays; repeated executions SHALL retain their own dates, origins, fares and capacity. Unknown modes, fractional days, dates, hotel associations and excluded costs SHALL remain explicit. Unreviewed or changed narratives SHALL be labelled as pending semantic review rather than source unavailability.

#### Scenario: Foreign group and mixed fare
- **WHEN** a fixed hotel table shares traveler rates plus indicative airfare
- **THEN** the rates reference the complete accommodation group with a partial fare and original additional-cost meaning, without synthesizing a complete total

#### Scenario: Related executions and narrative extras
- **WHEN** a primary trip has related future execution rows or a restaurant credit/single supplement
- **THEN** those facts do not replace its own date, fare, route or offer ownership

#### Scenario: Partial stay membership changes
- **WHEN** one owned stay cell changes or an additional hotel/category member appears while a reviewed member remains
- **THEN** normalization does not allocate all nights to the surviving reviewed member and retains the record pending accommodation review

#### Scenario: Icon-separated day fragments
- **WHEN** a daily paragraph contains narrative followed by an icon and a source label prefixed by a decorative equals sign
- **THEN** its display description puts the narrative and label on separate ordered lines, and the original extracted text remains traceable

#### Scenario: Literal equals in prose
- **WHEN** a paragraph contains an equals sign without the observed icon separator structure
- **THEN** the literal sign and adjacent text remain in the displayed prose

### Requirement: Dalahoo positive current publication
Only an individually qualified Persian fixed departure SHALL be current: fresh matching primary listing, future exact departure, enabled same-tour registration and nonclosed capacity, evidenced exact origin and complete ordered route, timing, applicable included mode or explicitly reviewed onsite transport nonapplicability, applicable accommodation and coherent source-owned fare. Coherent published base fares with explicitly additional costs MAY qualify while retaining partial price completeness and original currency/basis; no complete total SHALL be invented. Visa/services, expired pages and ambiguous or stale checks SHALL remain noncurrent with reasons. Publication SHALL require agency confirmation and SHALL NOT assert remaining inventory.

#### Scenario: Qualified day trip
- **WHEN** a listed future day trip satisfies source-owned route, transport, fare and registration gates
- **THEN** its validated persisted offer is current with accommodation not applicable and fresh provenance

#### Scenario: Candidate fails qualification
- **WHEN** a listed candidate lacks complete route or accommodation evidence or has ambiguous price meaning
- **THEN** its useful facts remain archived and normalized without appearing in current search

#### Scenario: Overnight domestic narrative
- **WHEN** an observed daily program explicitly orders visits and the owned stay cells identify an eco-lodge or hotel with labelled nights
- **THEN** normalization preserves that itinerary and accommodation without duplicating responsive cells or rounding fractional duration

#### Scenario: Foreign published base fare
- **WHEN** a future listed departure has enabled registration, qualified route and lodging, and a labelled per-person hotel-group rate plus explicitly indicative additional airfare
- **THEN** its published offer may be current with partial pricing, the complete hotel association and no invented final total

#### Scenario: New narrative needs review
- **WHEN** the source program has not been interpreted or has materially changed
- **THEN** it remains noncurrent pending semantic review with its source facts preserved and is not reported as unavailable on the source

#### Scenario: Qualified onsite experience
- **WHEN** a reviewed future listed venue experience has enabled registration, exact venue/timing and a coherent base admission fee without included vehicle travel
- **THEN** it may qualify with explicit transport nonapplicability and preserved additional-cost or credit context, without fabricating a transport mode or complete price

### Requirement: Reproducible Dalahoo evidence
Representative fixtures and a sanitized manifest SHALL identify source URL, capture timestamp/checksum and owner selectors. Acceptance SHALL compare persisted bundles with scoped independent operator CDP observations and report actual workload and resource measurements without claiming site-wide coverage.

#### Scenario: Trace a rate association
- **WHEN** a reviewer inspects a normalized hotel rate
- **THEN** the fixture and field evidence identify its originating source group and capture

### Requirement: Dalahoo complete sitemap candidate discovery
Dalahoo live discovery SHALL check the default sitemap and robots Sitemap declarations, follow all discovered in-scope indexes and URL sets with bounded resumable traversal, deduplicate maps/candidates and preserve map ownership, capture time/checksum and URL-family counts. Declared roots SHALL supplement or replace an unavailable default. Failed/budget-interrupted traversal SHALL report partial coverage and retain successful maps and pending work; inaccessible sitemaps SHALL report unavailable coverage. Completed inventories MAY be reused within their documented freshness window. Sitemap tour candidates SHALL join the bounded detail frontier separately from primary-list membership; sitemap-only candidates SHALL NOT acquire invented positive listing evidence. Current qualification and listing-only offers SHALL retain their existing evidence gates. Status and discovery-only commands SHALL distinguish map coverage, discovered candidates and collected/normalized details.

#### Scenario: Missing default with declared maps
- **WHEN** the default sitemap is missing or invalid and robots declares scoped maps
- **THEN** discovery traverses those roots and children, deduplicates overlaps/cycles and records complete or partial graph coverage

#### Scenario: Cutoff and persisted resume
- **WHEN** traversal stops after some successful maps
- **THEN** the next bounded run resumes unresolved maps without refetching unchanged completed maps and preserves candidate provenance

#### Scenario: Sitemap-only historical trip
- **WHEN** a trip is indexed but lacks fresh matching primary-list evidence
- **THEN** it can be collected and archived with sitemap provenance but is not published current from indexing alone

#### Scenario: Primary listing omitted from sitemap
- **WHEN** a fresh qualifying listed departure is absent from the sitemap
- **THEN** it remains in discovery and qualification under its independent listing evidence

#### Scenario: Unsafe oversized or invalid child
- **WHEN** a child is outside source scope, exceeds payload/parser bounds or is invalid
- **THEN** collection rejects unsafe requests/retention, records excluded or partial coverage and never certifies a successful empty map

#### Scenario: No accessible sitemap
- **WHEN** no root yields a valid accessible sitemap
- **THEN** sitemap status is unavailable or partial as evidenced while primary listing discovery remains separate

### Requirement: Dalahoo discovered candidate examination and persistence
Every valid discovered trip candidate in the combined primary-listing and sitemap cohort SHALL receive a bounded resumable detail examination. The archive SHALL preserve candidate identity, source time/hash, classifier version and approval, source rejection, pending semantic review or collection failure with reasons. A budget cutoff SHALL leave unexamined work pending; failure or missing extraction rules SHALL NOT be reported as source unavailability. Fresh completed decisions SHALL be reusable; changed evidence, membership, age or normalization version SHALL require reassessment. Approved offers SHALL pass shared bundle validation and be persisted through BaseTravelCrawler into the normalized catalog with their own origin, ordered visits, timing, transport, applicable stays and coherent fare associations. Rejected/historical facts SHALL remain separately identifiable and noncurrent; source discovery counts SHALL remain distinct from examined, normalized and approved counts. Completion SHALL require reconciliation of the selected discovery cohort with decisions and persisted bundles, with failures and semantic work reported explicitly.

#### Scenario: Resume a complete discovered cohort
- **WHEN** a request or tour budget stops candidate examination partway through a combined cohort
- **THEN** subsequent bounded runs progress through remaining candidates, preserve successful captures and report examined and pending counts separately

#### Scenario: Explicit historical rejection
- **WHEN** a sitemap detail explicitly has an expired departure or closed registration
- **THEN** its dated source facts and rejection reasons are retained without publishing a current tour from sitemap indexing

#### Scenario: Narrative implementation is pending
- **WHEN** an otherwise viable future departure has an unreviewed program
- **THEN** it remains pending semantic review until the developer interprets the owned source claims and implements their mapping, rather than being classified unavailable

#### Scenario: Approved relationship persistence
- **WHEN** a candidate passes all preserved positive current-offer gates
- **THEN** the validated persisted bundle retains the exact origin, all ordered visits, execution-owned dates and fare and complete accommodation group associations

#### Scenario: Changed or failed examination
- **WHEN** membership, evidence, freshness or normalizer version changes, or an examination fails
- **THEN** the candidate requires reassessment or a reported bounded retry and cannot be counted as a fresh approved complete result

#### Scenario: Multiple labelled boarding locations
- **WHEN** the same execution explicitly lists separate Tehran and Karaj boarding locations and times
- **THEN** the normalized product retains both exact options and each offer/departure owns its own location and evidenced time without treating them as successive itinerary stops

#### Scenario: Walking or onsite urban program
- **WHEN** a reviewed source explicitly describes walking visits or an onsite venue event without included vehicle travel
- **THEN** normalization preserves the walking facts or explicitly not-applicable transport and source-owned venue without fabricating a bus or rejecting the source for lacking one

## MODIFIED Requirements

### Requirement: Dalahoo shared provider and resumable collection
The Dalahoo provider SHALL inherit BaseTravelCrawler and use its validated bundle orchestration and checkpoints. It SHALL collect anonymous scoped public HTTP HTML, robots and sitemap XML using bounded pooled requests, decoded sizes, parser complexity, pacing, runtime and persisted discovery, with separate raw archive and normalized catalog. Identity and help SHALL perform no collection; live quotes SHALL remain unsupported.

#### Scenario: Cutoff and resume
- **WHEN** a budget interrupts detail collection
- **THEN** completed raw units remain reusable and pending units are retained for a subsequent bounded run

#### Scenario: Incomplete discovery
- **WHEN** a listing fails or its expected markup is absent
- **THEN** old observations remain retained without certifying a successful empty or newly current membership

## ADDED Requirements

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

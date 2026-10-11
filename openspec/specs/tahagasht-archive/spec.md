# tahagasht-archive Specification

## Purpose

Retain a resumable scoped archive of public Tahagasht pages, category cards, articles and source evidence.
## Requirements
### Requirement: Scoped public discovery
Collection SHALL canonicalize supported primary-site/magazine URLs, remove tracking variants and honor public robots rules and sitemap discovery.

#### Scenario: Nested sitemap
- **WHEN** an index sitemap references older URL-set sitemaps
- **THEN** supported public URLs are discovered without entering unrelated external scope

#### Scenario: Robots precedence
- **WHEN** matching allow/disallow rules have different specificity
- **THEN** the longest applicable rule determines permission

### Requirement: Durable inventory frontier
The archive SHALL persist resumable page states, versions, extracted entities and observation times with writer isolation.

#### Scenario: Interrupted frontier
- **WHEN** a crawler is interrupted with work remaining
- **THEN** status inspection retains the running/pending frontier and resume can continue

### Requirement: Category expansion evidence
Tour category collection SHALL retain every observed card occurrence and category membership, exhausting recognized show-more/origin controls within bounds and reporting incompleteness.

#### Scenario: Same URL different offer
- **WHEN** two visible category cards share a package URL but have different departures or prices
- **THEN** both occurrences and their source evidence remain

#### Scenario: Excluded card
- **WHEN** a source card is marked unavailable
- **THEN** the archive retains the observation with its excluded status without qualifying it for current app display

### Requirement: Magazine records
Magazine collection SHALL retain supported public WordPress article and media metadata with canonical permalinks and source versions.

#### Scenario: Article update
- **WHEN** a public article changes after a prior capture
- **THEN** the new version is recorded and the previous observation remains in history

### Requirement: Audit import and report
Saved captures SHALL support separate evidence import, entity extraction, integrity verification and report/export commands without requiring a new live page visit.

#### Scenario: Import-only audit
- **WHEN** rendered audit captures already exist and the writer lane is free
- **THEN** the import-only command persists those observations

### Requirement: Semantic card price units
Listing price observations SHALL retain original labels/display/amount text and capture explicitly published currency units, including the recognized toman icon, with unit evidence. Missing or conflicting units SHALL remain unknown.

#### Scenario: Toman icon with starting price
- **WHEN** a category price shows a numeric amount, `شروع قیمت از` and `icon-toman`
- **THEN** its amount and label remain unchanged and the observation includes toman and icon evidence

#### Scenario: Missing or conflicting unit
- **WHEN** no recognized unit exists or published unit text conflicts with an icon
- **THEN** no single currency unit is invented


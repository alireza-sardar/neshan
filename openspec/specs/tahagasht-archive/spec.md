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

### Requirement: Semantic detail price units
Detail price components SHALL retain original amount/text and use explicitly published currency text or recognized currency icons. Missing/conflicting units SHALL remain unknown; wrapper names SHALL not supply an absent currency.

#### Scenario: Detail amount with toman icon
- **WHEN** a detail component contains an amount and `icon-toman` with no unit paragraph
- **THEN** the component records toman with icon evidence and preserves the original amount/text

#### Scenario: Detail unit conflict
- **WHEN** explicit currency text conflicts with its currency icon
- **THEN** no unambiguous currency is invented

### Requirement: Hotel and program section fidelity
Archived detail entities SHALL distinguish hotel introductions from daily program blocks by their source section, retaining every program entry in source order.

#### Scenario: Shared content class
- **WHEN** hotel and program sections both use `.pi-content`
- **THEN** only hotel-section blocks become hotels and program blocks retain their titles/descriptions as program entries

### Requirement: Efficient verified public HTTP collection
Recurring Tahagasht collection SHALL prefer verified pooled HTTP requests for public pages, robots/sitemaps and native category filters, with bounded workers, paced starts, payloads, retries, deadlines and request budgets. It SHALL preserve resumability, immutable sanitized source versions, all observed card occurrences and exact origin checks. Browser compatibility work SHALL be explicit and bounded where rendering is required.

#### Scenario: Category baseline and upcoming results
- **WHEN** an origin has baseline cards and an empty successful native upcoming filter
- **THEN** independent qualifying published availability is retained and the native filter observation remains evidenced

#### Scenario: Unexpected empty markup
- **WHEN** a response lacks expected listing markup and an explicit empty result
- **THEN** extraction health is failed/partial and previously valid category data is not silently replaced with an empty success

#### Scenario: Interrupted HTTP run
- **WHEN** a budget cutoff or cancellation interrupts collection
- **THEN** completed observations remain persisted and unfinished work resumes without a full archive scan

### Requirement: Detail hotel price-card provenance
Tahagasht detail extraction SHALL retain each published hotel-price card's boundary, ordered hotel members and matching price-row context across Python/offline and browser compatibility paths. Individual member facts SHALL come from their source hotel blocks; displayed amounts and currency evidence SHALL not be replaced by hidden sorting/filter values. Explicitly labelled fixed package hotel sections and a single package rate table SHALL retain the same scope identity and expected complete member count; absent, alternative or ambiguous section scope SHALL remain unresolved.

#### Scenario: Combination with five traveler rows
- **WHEN** a price card has two hotel blocks and five traveler price rows
- **THEN** both hotel blocks and all five price rows retain the same card identity and their own source facts

#### Scenario: Mixed price components
- **WHEN** a card publishes more than one currency component
- **THEN** all components preserve the same evidenced accommodation-card context and original units

#### Scenario: Offline extraction upgrade
- **WHEN** the extraction version changes without new source bytes
- **THEN** the archived page can be re-extracted offline while its immutable source history remains

#### Scenario: Fixed package hotel section
- **WHEN** the observed detail layout has one package table and an explicitly labelled complete fixed accommodation section
- **THEN** every hotel member and every component retain its package group identity and expected cardinality

#### Scenario: Ambiguous package sections
- **WHEN** hotel sections describe alternatives, have missing names or multiple unscoped rate tables
- **THEN** extraction does not fabricate a shared fixed accommodation association


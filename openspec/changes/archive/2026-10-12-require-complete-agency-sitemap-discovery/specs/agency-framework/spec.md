## MODIFIED Requirements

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

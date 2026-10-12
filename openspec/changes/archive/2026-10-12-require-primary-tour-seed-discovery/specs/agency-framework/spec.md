## ADDED Requirements

### Requirement: Primary tour seed discovery during onboarding
Agency implementers SHALL discover and verify the primary tour listing/category entry points for the requested source scope through the source's navigation and scoped operator-CDP observations of rendered controls and relevant requests. Owner-provided detail URLs SHALL be treated as examples rather than a complete seed inventory. Onboarding SHALL record sanitized seed URLs, source labels/scope, discovery provenance and observation time, membership source, pagination/termination semantics, overlaps and included/excluded/pending coverage. Published links and observed requests SHALL establish seed parameters; guessed query values, sitemap entries and generic navigation links SHALL NOT prove current-offer membership. Listing discovery coverage SHALL be reported separately from detail interpretation, normalization and current-offer qualification.

#### Scenario: Owner supplies one detail example
- **WHEN** the owner supplies a tour detail URL while requesting an agency crawler
- **THEN** the implementer investigates the source's primary listing families and records the verified seeds and their scope before claiming discovery completeness

#### Scenario: Multiple primary listing families
- **WHEN** source navigation exposes separate primary tour categories within the requested scope
- **THEN** the implementer accounts for each category, retains membership provenance through deduplication and explicitly reports any omitted or pending category

#### Scenario: Bounded or failed listing exploration
- **WHEN** a seed has unvisited pagination, an unobserved control or failed collection
- **THEN** discovery is reported partial or pending and neither seed discovery nor a bounded detail sample establishes all current tours

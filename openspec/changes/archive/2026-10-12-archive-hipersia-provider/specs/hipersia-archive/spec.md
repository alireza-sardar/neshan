## MODIFIED Requirements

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

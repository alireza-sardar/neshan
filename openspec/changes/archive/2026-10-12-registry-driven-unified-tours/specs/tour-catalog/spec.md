## MODIFIED Requirements

### Requirement: Incremental versioned offer search projection
The catalog SHALL atomically maintain indexed safe offer-level search facts after normalization and provide an explicit streamed backfill for existing bundles. Refresh SHALL iterate Tours-enabled registry entries independently. Disabled agencies' stored rows SHALL remain intact but be excluded from v2 reads. V2 searches SHALL NOT load all bundle JSON on each request. Eligibility SHALL expire with evidence time. Pagination SHALL bind a normalized request and coherent catalog version, rejecting changed versions with 409.

Incompatible stored projection interpretations SHALL require explicit streamed rebuild; request handlers SHALL NOT rebuild them.

#### Scenario: Independent agency update
- **WHEN** one agency saves a changed bundle
- **THEN** only its affected projection refreshes and other agencies remain queryable

#### Scenario: Catalog changes between pages
- **WHEN** a cursor is used after a catalog or eligibility version change
- **THEN** the API returns 409 instead of mixing pages

#### Scenario: Unchanged page sequence
- **WHEN** the same request and catalog version are paged
- **THEN** stable offer identities appear once in deterministic order

#### Scenario: Projection interpretation changes
- **WHEN** a geography or projection format revision is incompatible with the stored index
- **THEN** v2 returns a typed rebuild-needed temporary unavailable response until explicit streamed rebuild completes, without rebuilding during a request

#### Scenario: Reader and index version mismatch
- **WHEN** a stored search projection has a different interpretation version than the v2 reader
- **THEN** the reader returns a typed rebuild-needed response, does no request-time repair and does not expose stale offer facts

#### Scenario: Disabled agency retained invisibly
- **WHEN** a registered provider is disabled for Tours while its indexed rows remain
- **THEN** search, meta and facets exclude those rows without deleting them

#### Scenario: Agency refresh failure isolation
- **WHEN** a newly registered agency's projection refresh fails
- **THEN** its failure is reported and other enabled agencies' current rows remain queryable

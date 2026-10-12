# tour-catalog Specification

## Purpose

Store validated immutable tour history and serve interoperable source/evidence interfaces separately from raw agency archives.
## Requirements
### Requirement: Separate catalog and atomic history
The shared catalog SHALL store validated bundles separately from agency archives and atomically preserve immutable bundle versions and current projections.

#### Scenario: Bundle update
- **WHEN** a changed tour is imported
- **THEN** the current bundle updates while the old version and source evidence remain

#### Scenario: Save failure
- **WHEN** an update fails during association persistence
- **THEN** a partial current version is not committed

### Requirement: Source and field evidence access
Catalog consumers SHALL be able to retrieve an entity's field evidence and original source observations with checksums and observation/extraction metadata.

#### Scenario: Price evidence
- **WHEN** amount_decimal evidence is requested for a price entity
- **THEN** its supporting source and field path are returned

### Requirement: Schema and exports
The catalog SHALL publish JSON Schema/tool request contracts and export bundles retaining unknown and raw internal source values.

#### Scenario: Round-trip export
- **WHEN** an exported bundle is validated again
- **THEN** unknown values and extra source attributes survive

### Requirement: CLI and local agent interface
Catalog interfaces SHALL support import, search, get, offers, evidence, source, compare, quote, schema, export, verify and report through documented CLI/local HTTP routes. Search and offer access SHALL apply origin constraints to each offer’s identified origin, falling back to product origins only for offers without an identified origin, using the existing location matching semantics. Search results SHALL expose effective origins and departures associated with the matching offers, without borrowing a different origin’s offers or schedules.

#### Scenario: Local tooling
- **WHEN** GET /v1/tools and POST /v1/search are requested
- **THEN** tool schemas and validated search responses are available

#### Scenario: Invalid request
- **WHEN** a malformed comparison or quotation request is posted
- **THEN** a validation error is returned

#### Scenario: Owned catalog origin
- **WHEN** a product lists origins A and B and an offer identifies B
- **THEN** search and constrained offer access for A exclude that offer even if its other constraints match

#### Scenario: Catalog origin fallback
- **WHEN** an offer does not identify an origin
- **THEN** its product origin alternatives remain available for matching and the returned schedule retains only applicable offer departures

### Requirement: Quote request identity
Quote results SHALL retain the original exact request and its fingerprint, including an explicit unsupported status when no provider quotation exists. Tahagasht SHALL distinguish supported evidenced online configurations from unsupported static advertisements and unobserved flows.

#### Scenario: Unsupported quote
- **WHEN** Tahagasht is asked for a live package quote without an implemented online configuration
- **THEN** the response preserves the request and returns unsupported

#### Scenario: Supported online quote
- **WHEN** Tahagasht supports the requested online configuration
- **THEN** its source result retains the exact original request and fingerprint without replacing published catalog offers

### Requirement: Catalog verification
Catalog verification SHALL check referential integrity, stored checksums and projection/version consistency.

#### Scenario: Tampered source
- **WHEN** an original source payload is modified without its recorded checksum
- **THEN** verification fails that source

### Requirement: Inspectable offer rate context
The catalog SHALL expose a queryable current offer/rate/stay projection identifying the product, offer, price line, ordered accommodation stay, hotel, meal/nights and known traveler/room/bed/charge rules, retaining original price labels and decimal component arrays. Unbound offers SHALL remain visible with explicit unbound association status and null hotel facts. Installing the projection SHALL preserve normalized payloads, source evidence and immutable history.

#### Scenario: Hotel-bound rate
- **WHEN** two hotels publish separate traveler rates
- **THEN** projection rows join each rate only to its offer's associated hotel/stays, retaining stay ordinal

#### Scenario: Unbound or multi-stay rate
- **WHEN** an offer has no accommodation or has multiple ordered stays
- **THEN** it appears with null hotel context or one ordered row per stay respectively, without assigning an invented hotel or summing duplicated rates

#### Scenario: Existing catalog installation
- **WHEN** the additive projection is installed on an existing catalog
- **THEN** source amounts, normalized records and retained history remain unchanged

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


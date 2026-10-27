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

The projection MAY assign several products from one agency to an opaque source-owned travel family. It SHALL retain every offer row and its owning product/family identity. Filtering SHALL evaluate all active predicates against one offer before family grouping. Search totals, agency counts and pagination SHALL count matching families, and the selected representative SHALL be one of that family's matching offers. Family detail SHALL expose a bounded current date axis and, for one selected exact date, only the compact hotel/rate options owned by offers on that date. Loading full normalized detail SHALL remain scoped to the selected product bundle.

Incompatible stored projection interpretations SHALL require explicit streamed rebuild; request handlers SHALL NOT rebuild them. Agency availability and partial-refresh warnings SHALL reflect the latest relevant completed refresh outcome for that agency. A later successful refresh SHALL clear a prior partial-failure warning for that agency without changing retained run history; a latest failed refresh SHALL remain visible while other enabled agencies' current rows remain queryable.

#### Scenario: Independent agency update
- **WHEN** one agency saves a changed bundle
- **THEN** only its affected projection refreshes and other agencies remain queryable

#### Scenario: Catalog changes between pages
- **WHEN** a cursor is used after a catalog or eligibility version change
- **THEN** the API returns 409 instead of mixing pages

#### Scenario: Unchanged page sequence
- **WHEN** the same request and catalog version are paged
- **THEN** stable family identities appear once in deterministic order

#### Scenario: Projection interpretation changes
- **WHEN** a geography, family or projection format revision is incompatible with the stored index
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

#### Scenario: Later agency refresh succeeds
- **WHEN** an agency has a historical partial-refresh failure and its newest relevant completed refresh succeeds
- **THEN** its search response omits the historical partial-failure warning while retained history remains inspectable

#### Scenario: Same-offer family filtering
- **WHEN** one family has date A only with hotel X and date B only with hotel Y
- **THEN** a date-A plus hotel-Y constraint does not match that family

#### Scenario: Family option query
- **WHEN** the client selects one current family date
- **THEN** the catalog returns only current offers on that date with their owning product, hotel, rate and price facts, without reading unrelated family bundles

### Requirement: Indexed sellable-card option relationships
The versioned search projection SHALL retain every eligible offer with its normalized product identity and optional reviewed dynamic-family identity. The effective card identity SHALL be the reviewed family for explicitly grouped dynamic packages and the normalized product for all other tours. It SHALL materialize safe departure, accommodation, transport, price, availability and observation facts sufficient to query coherent option relationships without reading every normalized bundle. A projection rebuild SHALL preserve normalized bundles, raw evidence and immutable history.

#### Scenario: Fixed product projection
- **WHEN** one normalized product owns several current offers
- **THEN** the projection retains every offer under that product's card identity and does not merge their individual relationship facts

#### Scenario: Dynamic family projection
- **WHEN** bounded products share a reviewed exact route and stay-length family identity
- **THEN** their offers share one card identity while product IDs and owned facts remain distinct

#### Scenario: Same-offer relationship query
- **WHEN** date and accommodation constraints are applied
- **THEN** each matching price, transport and availability fact comes from one offer satisfying both constraints

#### Scenario: Incompatible projection version
- **WHEN** the stored projection predates the option relationship fields
- **THEN** v2 returns the typed rebuild-needed response until an explicit offline rebuild completes

### Requirement: Projected traveler price relationships
The versioned search projection SHALL retain public normalized `PriceLine` relationship facts needed for a party total: source label, traveler category, age bounds, bed requirement, room occupancy, quantity constraints, known currency components and observation time. The options query SHALL return a bounded deduplicated set from current offers that own the selected card, departure and accommodation. It SHALL report capacity only when the applicable offers agree and SHALL never derive a traveler rate from a fixed-party package amount.

#### Scenario: One row per traveler type
- **WHEN** a departure publishes adult twin, adult single, child with-bed, child without-bed and infant rows
- **THEN** the option response preserves all five distinct rows and their currency components

#### Scenario: Conflicting capacity
- **WHEN** applicable offer rows disagree on departure capacity
- **THEN** the party response reports capacity as unknown instead of choosing a bound

#### Scenario: Fixed search constraint
- **WHEN** a normalized line records a fixed traveler count in its quantity constraints
- **THEN** the projection exposes the constraint so the generic client disables extrapolation

### Requirement: Periodic cached interaction facts
The periodic agency refresh SHALL collect and normalize every source fact exposed through interactive tour selection, including departures, accommodation and room choices, transport facts, traveler price rows, capacity, availability and observation time. Search, detail and option projection readers SHALL operate only on the local catalog and projection and SHALL NOT invoke an agency provider, browser, source API, currency service or live-quote engine. Missing relationships SHALL remain unknown until a later refresh.

#### Scenario: Option selection uses the catalog
- **WHEN** a user changes a date, hotel, room, transport or traveler count
- **THEN** the response and calculation use only saved owned facts and initiate no source request

#### Scenario: Cached fact is unavailable
- **WHEN** the latest periodic refresh did not capture a requested relationship
- **THEN** the app reports it as unknown or unsupported and links to the public source instead of fetching it interactively

### Requirement: Large-catalog card and option projection
The catalog SHALL materialize versioned per-card aggregates and indexed offer/departure/accommodation relationships during offline projection so interactive search and option paging remain bounded as enabled agencies exceed 100,000 offers.

#### Scenario: Hundred-thousand-offer interaction budget
- **GIVEN** a representative projection with at least 100,000 current offers and a card with at least 36,000 option rows
- **WHEN** representative card searches and 20-row option pages are measured locally against the saved catalog
- **THEN** each search SHALL complete in under 1 second
- **AND** each option page SHALL complete in under 300 milliseconds
- **AND** the measurement SHALL report row counts, workload, response bytes, CPU, wall time and peak RSS

#### Scenario: Atomic aggregate publication
- **WHEN** the offline projection rebuild completes after the periodic agency refresh
- **THEN** its evidence rows, card aggregates and indexed option relationships SHALL become readable together
- **AND** an incremental product save SHALL mark materialized aggregates dirty
- **AND** while dirty, readers SHALL use authoritative offer rows instead of partially updated summaries
- **AND** a reader SHALL reject an incompatible projection rather than serve mismatched facts

#### Scenario: Relationship fidelity survives materialization
- **WHEN** a card contains multiple dates, accommodations, rooms, flights or price rows
- **THEN** every option relationship SHALL remain traceable to one complete normalized offer and its owned departure
- **AND** precomputation SHALL NOT combine facts from different offers or stay lengths


## MODIFIED Requirements

### Requirement: Additive unified v2 search API
Authenticated v2 meta and places GET routes and CSRF-protected search/detail POST routes SHALL expose only eligible offers from Tours-enabled registered agencies without crawl work or Maps quota. Agency SHALL be a multi-select filter. Meta SHALL carry agency counts/freshness/capabilities and offer facets; places SHALL match canonical names/aliases with current counts and optional empty places. Search SHALL return safe offer facts, matched/unknown score, contextual facets, normalized request echo, agency warnings, total and versioned cursors. Detail SHALL preserve existing facts and all current departures with offer-shaped choices and valid preselection. V2 agency name_fa SHALL use the same Persian display name in meta, search and detail. Agency IDs SHALL be validated against the enabled registry at request time, with unknown or disabled IDs rejected as a validation error. Registered enabled agencies with no projected rows SHALL appear in meta with zero counts and an unavailable warning; a failed agency SHALL NOT block healthy ones. Existing v1 and quote contracts SHALL remain unchanged.

Contextual facets SHALL retain every useful reviewed option with zero counts where applicable and four availability choices. V2 places and place facets SHALL publish `name_fa` only when it is a reviewed Persian-script label without Latin fallback. For a same-country province and city with the same canonical Persian or English name and identical sets of currently eligible destination offers, they SHALL publish only the city; if the sets differ, both reviewed choices SHALL remain. Hidden place IDs SHALL remain valid exact filter identifiers. Detail SHALL supply safe offer-owned quote inputs and consolidate identical source presentations while retaining their offer IDs. Places SHALL handle unresolved parents. For a foreign place with an evidenced country_code, parent_name_fa SHALL be that country’s Persian registry name when available, otherwise null; an English region or city name SHALL NOT be used as its parent. Incompatible projections SHALL produce a typed rebuild-needed error. TELEGRAM_TOURS_V2_ENABLED SHALL default false and gate v2 with bootstrap feature metadata while preserving v1.

#### Scenario: Multi-agency search
- **WHEN** agency_ids is empty
- **THEN** all eligible offers from Tours-enabled registered agencies can match while registered but disabled agencies remain excluded

#### Scenario: Contextual facet
- **WHEN** destination and transport filters are active
- **THEN** each facet is counted under the other active filters rather than its own filter

#### Scenario: Private or unauthenticated access
- **WHEN** a caller lacks authentication or POST CSRF
- **THEN** access is rejected and no raw source, cookie or private payload is exposed

#### Scenario: Detail departure selection
- **WHEN** a fixed-date product detail is opened with an offer choice
- **THEN** all its current applicable departures remain selectable and the preselected offer belongs to this product

#### Scenario: V1 compatibility
- **WHEN** the existing v1 routes or quote endpoint are called
- **THEN** their request and response meanings remain unchanged

#### Scenario: Persian agency metadata
- **WHEN** a source bundle has a bilingual or English fallback agency name
- **THEN** v2 search/detail and meta use the same reviewed Persian name_fa without modifying the stored bundle

#### Scenario: Zero-count choices and availability
- **WHEN** other active filters remove all offers for a current facet option
- **THEN** its option remains with count zero and availability has available, limited, sold_out and unknown options

#### Scenario: Offer-owned live quote inputs
- **WHEN** a current Tahagasht offer supports date-selected quoting
- **THEN** detail supplies safe source origin choices and request constraints for that offer without reusing a published accommodation identifier as live inventory

#### Scenario: Opt-in rollout
- **WHEN** TELEGRAM_TOURS_V2_ENABLED is absent or false
- **THEN** authenticated v2 routes return 503 with tours_v2_disabled, the bootstrap reports v2 disabled, and v1 remains available

#### Scenario: Parentless place autocomplete
- **WHEN** a matching canonical place has no country or parent code
- **THEN** places returns it with parent_name_fa null instead of failing

#### Scenario: Every known facet choice
- **WHEN** a reviewed, nonduplicative known location, transport, trip kind, duration or availability option has no matching current offer under the other filters
- **THEN** its facet count is zero and the option remains present

#### Scenario: Duplicate source presentation
- **WHEN** multiple Tahagasht category cards have the same source item identity and equivalent offer facts
- **THEN** detail presents one choice with all source offer IDs preserved, while distinct variants remain separate

#### Scenario: Incompatible search projection
- **WHEN** the indexed projection version differs from the reader
- **THEN** v2 returns a typed temporary error requiring an explicit rebuild and v1 remains available

#### Scenario: Foreign place parent in Persian
- **WHEN** a foreign city or region has a reviewed country_code mapping with a Persian country name
- **THEN** places returns that country name as parent_name_fa, even if its region has an English name

#### Scenario: Missing Persian country parent
- **WHEN** a foreign place has no reviewed country mapping or the mapping lacks a Persian name
- **THEN** parent_name_fa is null rather than a Latin region or the city’s English name

#### Scenario: Unreviewed Latin place label
- **WHEN** a canonical province has only a Latin `name_fa` fallback
- **THEN** v2 places and place facets omit it while its registry identity and exact filter semantics remain available

#### Scenario: Equivalent same-name province and city
- **WHEN** a same-country province and city share a canonical name and exactly the same current eligible destination offer IDs
- **THEN** v2 places and destination facets expose the city alone, including when both counts are zero

#### Scenario: Distinct same-name province and city
- **WHEN** a same-name province and city have different current eligible destination offer sets
- **THEN** v2 places and destination facets retain both reviewed choices with their respective counts

#### Scenario: Third registered agency
- **WHEN** a third Tours-enabled agency with current projected offers is registered
- **THEN** its Persian name, capabilities, counts and offer facts appear in meta, facets and agency-filtered search

#### Scenario: Invalid or disabled agency filter
- **WHEN** agency_ids contains an unknown or Tours-disabled slug
- **THEN** the v2 request returns a clear 422 validation error

#### Scenario: Registered agency without projection
- **WHEN** a Tours-enabled agency has no projected offers or its refresh fails
- **THEN** meta reports zero current offers and a typed agency warning while other agencies remain available

## MODIFIED Requirements

### Requirement: Additive unified v2 search API
Authenticated v2 meta and places GET routes and CSRF-protected search/detail POST routes SHALL expose only eligible Tahagasht and Dalahoo offers without crawl work or Maps quota. Agency SHALL be a multi-select filter. Meta SHALL carry agency counts/freshness/capabilities and offer facets; places SHALL match canonical names/aliases with current counts and optional empty places. Search SHALL return safe offer facts, matched/unknown score, contextual facets, normalized request echo, agency warnings, total and versioned cursors. Detail SHALL preserve existing facts and all current departures with offer-shaped choices and valid preselection. V2 agency name_fa SHALL use the same Persian display name in meta, search and detail. Existing v1 and quote contracts SHALL remain unchanged.

#### Scenario: Multi-agency search
- **WHEN** agency_ids is empty
- **THEN** all eligible Tahagasht and Dalahoo offers can match while Hipersia remains excluded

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

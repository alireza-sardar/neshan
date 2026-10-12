## ADDED Requirements

### Requirement: Additive unified v2 search API
Authenticated v2 meta and places GET routes and CSRF-protected search/detail POST routes SHALL expose only eligible Tahagasht and Dalahoo offers without crawl work or Maps quota. Agency SHALL be a multi-select filter. Meta SHALL carry agency counts/freshness/capabilities and offer facets; places SHALL match canonical names/aliases with current counts and optional empty places. Search SHALL return safe offer facts, matched/unknown score, contextual facets, normalized request echo, agency warnings, total and versioned cursors. Detail SHALL preserve existing facts and all current departures with offer-shaped choices and valid preselection. Existing v1 and quote contracts SHALL remain unchanged.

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

## MODIFIED Requirements

### Requirement: Exact location filters
Legacy v1 origin/destination filters SHALL require normalized equality against supplied city/name/code/bilingual aliases rather than partial-name or inferred country matches. Each offer SHALL match its own identified origin when supplied; only an offer without an identified origin SHALL fall back to the product origin alternatives.

#### Scenario: Exact alias
- **WHEN** a source location publishes Beijing and پکن aliases
- **THEN** either exact alias can match

#### Scenario: Partial destination
- **WHEN** only part of a location name is submitted
- **THEN** it does not match an exact destination filter

#### Scenario: Alternative origin ownership
- **WHEN** a product offers Tehran and Tabriz departures and its bus nine-night offer belongs to Tabriz
- **THEN** a Tehran bus nine-night query does not match that offer

#### Scenario: Originless offer fallback
- **WHEN** an offer has no identified origin and its product publishes Tehran as an origin
- **THEN** the exact Tehran alias can match that offer without inventing offer ownership

### Requirement: Comparable published prices
Legacy v1 price filters SHALL use complete known single-currency adult per-person double-room components, displaying IRR in toman and never using mixed/incomplete currency amounts as a comparable single price.

#### Scenario: Mixed currency no price filter
- **WHEN** an offer has EUR and unpriced flight components
- **THEN** it can remain visible with confirmation/price context

#### Scenario: Toman limit
- **WHEN** an IRR rate is filtered against a toman amount
- **THEN** the comparison divides IRR by ten

#### Scenario: Uncomparable sorted rate
- **WHEN** price order includes missing or mixed amounts
- **THEN** uncomparable rates follow comparable ones

### Requirement: Pagination and sort controls
Legacy v1 tour browsing SHALL default to 20 cards per page with a server maximum of 50 and support title, newest, departure, price ascending/descending and stars sorts.

#### Scenario: Next page
- **WHEN** a user requests the next offset
- **THEN** the response retains total/offset/limit metadata and returns the corresponding matches

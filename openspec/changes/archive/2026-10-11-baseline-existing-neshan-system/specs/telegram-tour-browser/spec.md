## Purpose

Browse the saved current Tahagasht catalog with exact filters and complete ordered routes without Maps quota.

## ADDED Requirements

### Requirement: Cached authenticated routes
The tour tab SHALL expose authenticated GET /api/tours/meta, CSRF-protected POST /api/tours/search and POST /api/tours/{id} using the saved catalog without starting a crawl or spending Maps quota.

#### Scenario: Exhausted Maps quota
- **WHEN** a user has spent all five Maps turns and opens tours
- **THEN** current catalog browsing remains available

#### Scenario: Deep link
- **WHEN** an authenticated user opens #tours
- **THEN** the tour tab can open directly

### Requirement: Current-only access boundary
Search, facets and direct detail access SHALL enforce current eligibility regardless of legacy include-expired, include-excluded or listing-scope flags.

#### Scenario: Archive reopen attempt
- **WHEN** a caller requests all/unlisted or expired scope
- **THEN** stale/unverified/sold-out records stay hidden

#### Scenario: Inactive ID
- **WHEN** an archived inactive tour ID is requested directly
- **THEN** detail is unavailable

### Requirement: Exact location filters
Origin/destination filters SHALL require normalized equality against supplied city/name/code/bilingual aliases rather than partial-name or inferred country matches.

#### Scenario: Exact alias
- **WHEN** a source location publishes Beijing and پکن aliases
- **THEN** either exact alias can match

#### Scenario: Partial destination
- **WHEN** only part of a location name is submitted
- **THEN** it does not match an exact destination filter

### Requirement: Coherent offer browsing
Text, duration, exact departure, hotel, stars, meal, transport and price filters SHALL retain only same-offer matches and identify matching offers separately from other current detail choices.

#### Scenario: Dubai four nights five stars BB
- **WHEN** a query combines these requirements
- **THEN** a card matches only if one current associated offer satisfies all of them

### Requirement: Comparable published prices
Price filters SHALL use complete known single-currency adult per-person double-room components, displaying IRR in toman and never using mixed/incomplete currency amounts as a comparable single price.

#### Scenario: Mixed currency no price filter
- **WHEN** an offer has EUR and unpriced flight components
- **THEN** it can remain visible with confirmation/price context

#### Scenario: Toman limit
- **WHEN** an IRR rate is filtered against a toman amount
- **THEN** the comparison divides IRR by ten

#### Scenario: Uncomparable sorted rate
- **WHEN** price order includes missing or mixed amounts
- **THEN** uncomparable rates follow comparable ones

### Requirement: All ordered route stops
Cards and details SHALL show every explicitly ordered destination stop with arrows in source order, retaining alternative origins separately and adding only explicit return destinations.

#### Scenario: China route in RTL
- **WHEN** the route is Tehran, Beijing, Zhangjiajie, Hangzhou, Shanghai
- **THEN** the Persian UI displays تهران ← پکن ← ژانگجیاجی ← هانگژو ← شانگهای

#### Scenario: Unknown order
- **WHEN** only an unordered hotel-city fallback exists
- **THEN** the UI does not present it as a confirmed ordered itinerary

### Requirement: Pagination and sort controls
Tour browsing SHALL default to 20 cards per page with a server maximum of 50 and support title, newest, departure, price ascending/descending and stars sorts.

#### Scenario: Next page
- **WHEN** a user requests the next offset
- **THEN** the response retains total/offset/limit metadata and returns the corresponding matches

### Requirement: Source facts and private boundary
Details SHALL show supplied domain facts and appropriately labelled package/listing links while omitting raw payloads, filesystem paths, archive exports and missing/filler fields.

#### Scenario: Listing-only offer
- **WHEN** no direct package URL exists but a source category listing does
- **THEN** the listing link remains available with its distinct label

#### Scenario: Explicit zero or negative fact
- **WHEN** a meaningful zero price or false attribute is supplied
- **THEN** it remains distinguishable from missing data

### Requirement: Cache invalidation
Catalog views SHALL invalidate on database/WAL changes and advancing freshness time so expired evidence cannot remain visible indefinitely.

#### Scenario: No database write but age advances
- **WHEN** listing evidence crosses the 24-hour freshness limit
- **THEN** current search/facets stop admitting it

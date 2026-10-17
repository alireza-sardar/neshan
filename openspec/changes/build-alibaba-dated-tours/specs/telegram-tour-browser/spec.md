## MODIFIED Requirements

### Requirement: Concise truthful offer presentation
The preview SHALL render only evidenced route nodes, compact unknown facts, meaningful duration and availability labels, and one card for a grouped route + hotel + stay product whose offers differ by date, room or owned rate. It SHALL retain all offers in the detail picker, SHALL show only the selected offer's owned accommodation and room-rate group in the detail body, and shall not merge across agencies or merge products with different origin, hotel or stay duration. When an offer's partial base has no single-currency `price.original` but has sourced `price.components`, cards and details SHALL display those components in their original currencies without summing unlike currencies or calling them a payable total. Mixed components SHALL use one deterministic display order—IRR/toman, then USD, then EUR, then any future currency code—on cards, choices, summaries and other formatted price labels. Known mandatory `additional_costs` SHALL be labelled separately, and missing or malformed amounts SHALL never render as `undefined`, `null`, an invented zero or a separator glyph without adjacent content. Distinct choices SHALL show a source-owned rate, room, hotel, board or basis label when that fact distinguishes them; truly identical choices MAY collapse, and no difference SHALL be invented. Customer-facing labels SHALL use semantic Persian text rather than raw source API field names. Titles and compact routes SHALL use canonical normalized place names, while exact source labels remain provenance. A registration-channel card SHALL show its capacity-confirmation message once. A compact route SHALL collapse only consecutive identical display names, while the expanded route and data SHALL retain all source-owned stops. The agency count beside search results SHALL count only agencies with positive result counts under the current filters. Matched filter badges SHALL use readable Persian labels for generic match keys, including a text search, rather than exposing internal key names.

#### Scenario: Unknown origin with meeting point
- **WHEN** an offer has no origin city and its only stop equals its meeting point
- **THEN** the route omits that duplicate stop and the meeting point appears once on its separate line

#### Scenario: Same-tour departures
- **WHEN** same-agency offers of one tour differ only by date
- **THEN** one card shows the count of other dates while detail preserves their choice

#### Scenario: Grouped hotel package
- **WHEN** a hotel package product owns several date or room-rate offers for the same route, hotel and stay
- **THEN** search shows one card and detail presents the source-distinct choices without merging their prices, dates or room facts

#### Scenario: Repeated equivalent search rows
- **WHEN** one agency and tour produce repeated rows with the same displayed facts and date
- **THEN** they form one card without a false extra-date count, while distinct origin, price or hotel facts remain separate

#### Scenario: Partial multi-currency base
- **WHEN** an offer supplies two valid sourced base components in different currencies and a `from` price kind
- **THEN** the card, detail summary and choice show both formatted amounts in deterministic IRR-before-USD order with a partial-price label, without FX conversion or a payable-total claim

#### Scenario: Distinct source rate choices
- **WHEN** two choices share a departure but the source labels one adult double and the other adult single
- **THEN** both choices remain visible with those source-owned labels even if one price is not a comparable search base

#### Scenario: Separate mandatory extra
- **WHEN** the offer supplies a known mandatory visa charge outside its base components
- **THEN** the card and detail label that charge separately and preserve the need for agency confirmation

#### Scenario: No usable price amount
- **WHEN** a quote-required or malformed price has no displayable original amount or components
- **THEN** the UI requests inquiry and omits empty separators and fabricated numbers

#### Scenario: Wrapped price summary
- **WHEN** a detail price amount wraps below its kind label
- **THEN** spacing separates the label and amount without rendering a literal middle-dot at the end of either line

#### Scenario: Selected accommodation group
- **WHEN** a detail has two accommodation offers with different hotel and room-rate groups
- **THEN** changing the selected offer updates the displayed named hotels, evidenced cities/nights and room-category prices without showing the other group's hotels or assigning its prices

#### Scenario: Separate cost meaning
- **WHEN** a selected offer excludes airfare or a visa charge from its published room rate
- **THEN** the detail labels those amounts separately with their source currency and approximate or exact status, without showing a fabricated payable total

#### Scenario: Unavailable room category
- **WHEN** a selected offer has a source-owned room category explicitly unavailable for registration
- **THEN** the detail shows that category with its unavailable text instead of hiding it or displaying a zero price

#### Scenario: Registration capacity on a card
- **WHEN** an offer's registration-channel booking line already says capacity needs confirmation
- **THEN** the card shows that message once and does not repeat it in the availability badge

#### Scenario: Repeated consecutive stop
- **WHEN** consecutive source stops have the same display name
- **THEN** the compact route shows that name once and the expanded stop list retains both source stops in order

#### Scenario: Result agency count
- **WHEN** three enabled agencies are in meta but only one has results under active filters
- **THEN** the result summary counts one agency

#### Scenario: Text-search match badge
- **WHEN** a text query matches a tour title
- **THEN** the card shows a Persian search-match label without exposing the internal `query` key

#### Scenario: Source price field label
- **WHEN** detail renders a normalized rate originating from a source field such as `personPrice`
- **THEN** it shows a Persian semantic label and never exposes the raw field name

#### Scenario: Canonical place presentation
- **WHEN** an offer retains a source destination label with a parenthetical country suffix
- **THEN** its title and route show the canonical place name without the suffix while provenance retains the original label

#### Scenario: Long dated package choice list
- **WHEN** a grouped route + hotel + stay product owns more date choices than fit comfortably in the detail view
- **THEN** choices are ordered by nearest departure, the initial set stays compact, and an accessible control reveals the remaining dates without discarding them

#### Scenario: Changeable momentary price
- **WHEN** an offer's source marks its observed package price as not guaranteed
- **THEN** cards and details describe it as indicative/changeable rather than a firm per-person price

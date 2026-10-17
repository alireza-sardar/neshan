## MODIFIED Requirements

### Requirement: Explainable v2 matching and base prices
V2 matching SHALL exclude contradictions. An explicitly selected destination SHALL require evidenced matching destination ownership in both match modes; an unknown destination SHALL not qualify. For other active filters, relaxed mode SHALL include unknown facts with explicit unknown badges, while strict mode SHALL exclude them. Every sort SHALL rank fully matched offers before relaxed offers with unknown active facts, then apply that sort within each tier. All constraints SHALL use one offer including owned origins. Comparable IRR SHALL require an evidenced base adult per-person IRR amount, retain price kind/basis/completeness and exclusions, and never convert foreign currencies. Best sorting SHALL rank the count of matched active predicates first; when a date range is active, an evidenced in-range fixed/window departure SHALL precede unknown or on-request dates at the same match count; and only when a price bound is active SHALL comparable exact-price evidence break the next tie. Among equal-relevance results, best sorting SHALL distribute enabled agencies deterministically with bounded proportional fairness and SHALL prioritize one representative of each repeated same-agency short title before further results with that title. It SHALL prefer nearer upcoming evidenced departures and fresher listings within each agency and use stable identity ties. Distinct tours and offers SHALL remain separately reachable, and same-title count/position metadata SHALL not assert that their facts are identical. Within each match tier, ascending and descending price sorts SHALL place eligible offers with a comparable per-person IRR price before eligible offers without one; ascending/descending numeric price order then applies. Departure and duration sort meanings SHALL remain unchanged within a match tier. Stored historical or unqualified priced rows SHALL not enter current results merely to provide a price. Versioned cursors SHALL not reuse an earlier ranking algorithm's position.

#### Scenario: Unknown stars
- **WHEN** stars are filtered on an offer with unknown stars
- **THEN** relaxed includes it with unknown stars and strict excludes it

#### Scenario: Owned origin contradiction
- **WHEN** a Tehran query encounters a Tabriz-owned offer on a multi-origin product
- **THEN** that offer is excluded in both modes

#### Scenario: Foreign or partial price
- **WHEN** a rate is foreign-currency or a known IRR base excludes extra charges
- **THEN** foreign amounts never enter IRR filtering and partial bases retain nonfinal kind and exclusions

#### Scenario: Requested dates
- **WHEN** an on_request offer meets a date range
- **THEN** it appears only when include_on_request_dates is enabled and its unknown date is flagged

#### Scenario: Default agency fairness
- **WHEN** two or more enabled agencies have equally matched current offers and no price constraint is active
- **THEN** the first page interleaves their results deterministically without exact-price kind giving one agency all leading slots

#### Scenario: Price evidence is requested
- **WHEN** a price bound is active and equal-match offers differ in whether they have a comparable exact base
- **THEN** best ordering prefers the exact comparable base within that relevance tier

#### Scenario: Date evidence is requested
- **WHEN** a date range is active and equally matched offers include an evidenced in-range fixed departure and an unknown or on-request date
- **THEN** the evidenced fixed departure ranks first, with nearer eligible departures preferred locally

#### Scenario: Repeated title diversity
- **WHEN** multiple current offers from one agency share a short title, including distinct executions with different details
- **THEN** one title representative ranks before later same-title cards in its relevance tier, all offers remain individually pageable, and count/position metadata identifies title repetition without merging facts

#### Scenario: Cursor and explicit sorts
- **WHEN** a search is paged with the same request and catalog/ranking version
- **THEN** deterministic pages do not overlap, while an older ranking cursor requires refresh and price, departure and duration explicit sorts retain their documented order

#### Scenario: Selected destination is unresolved
- **WHEN** an offer has no evidenced matching destination for a selected destination
- **THEN** neither relaxed nor strict search returns that offer, and total and facets use the same exclusion

#### Scenario: Explicit sort with relaxed secondary facts
- **WHEN** destination and a secondary filter are active and results are sorted by price, departure or duration
- **THEN** offers matching every active filter precede offers with unknown secondary facts, with the selected sort applied within each tier and unknown badges retained

#### Scenario: Known price within a destination match tier
- **WHEN** current offers match the selected destination and some have comparable per-person IRR prices while others require a quote
- **THEN** both price sorts place the priced offers first within the same active-filter match tier, while departure and duration sorts keep their own order

#### Scenario: Stored but ineligible price
- **WHEN** a historical or unqualified offer has a known price and the eligible offers have no comparable price
- **THEN** the ineligible offer remains absent from results and cannot alter the price-sort order of current offers

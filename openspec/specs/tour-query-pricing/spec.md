# tour-query-pricing Specification

## Purpose

Filter coherent offer choices and calculate only supported published costs for an exact traveler party.
## Requirements
### Requirement: Same-offer filters
Legacy v1 and exact party-query origin, hotel, stars, meals, duration, transport, departure and price constraints SHALL be satisfied by one associated offer rather than by mixing incompatible options. An identified offer origin SHALL take precedence over product alternative origins; an offer without an identified origin SHALL use product alternatives with the consumer’s existing location matcher.

#### Scenario: Split hotel and meal matches
- **WHEN** one offer has five stars and another has BB but neither has both
- **THEN** a five-star BB query does not match

#### Scenario: Unknown exact departure
- **WHEN** an offer has only a month/window or unknown-year date
- **THEN** it does not match an exact departure day

#### Scenario: Origin and transport ownership
- **WHEN** origin A has a train seven-night offer and origin B has a bus nine-night offer
- **THEN** origin A combined with bus and nine nights does not return origin B’s offer

### Requirement: Traveler rate applicability
Party pricing SHALL select an unambiguous rate matching traveler category, explicit child/infant age boundaries, bed requirement and room sharing.

#### Scenario: Missing child age
- **WHEN** a child rate is requested without a known applicable age range
- **THEN** pricing reports missing information and requires a quote

#### Scenario: Occupancy mismatch
- **WHEN** the party cannot satisfy an advertised double-room sharing rate
- **THEN** the cheapest incompatible adult rate is not selected

### Requirement: Currency separation
Calculations SHALL accumulate known decimal monetary components separately by currency without inferred foreign exchange.

#### Scenario: Mixed currencies
- **WHEN** mandatory USD and IRR components are published
- **THEN** the totals stay separate and no single converted total is invented

### Requirement: Unknown and discount handling
Unknown/unpriced components and unverified discounts SHALL prevent a confirmed complete total rather than becoming zero or being applied automatically.

#### Scenario: Unpriced flight
- **WHEN** a mandatory flight component says نرخ پرواز
- **THEN** the known land amount can be reported as partial while the flight remains unpriced

#### Scenario: Discount policy text
- **WHEN** a policy mentions a possible discount without applicability evidence
- **THEN** it is not deducted

### Requirement: Complete total conditions
complete_total SHALL be populated only for an exact applicable offer with complete mandatory-cost coverage, no missing allocation information and no confirmation requirement.

#### Scenario: Exact amount incomplete coverage
- **WHEN** an exact advertised amount lacks a complete mandatory-cost assertion
- **THEN** complete_total is absent

#### Scenario: Complete exact party
- **WHEN** all exact party rates and mandatory costs are known and confirmation is not required
- **THEN** separate currency totals can be complete

### Requirement: Internal historical inspection boundary
Internal catalog queries SHALL distinguish expired/excluded options and explicit historical inspection from current-only Mini App browsing.

#### Scenario: Internal include-expired
- **WHEN** a local catalog consumer deliberately requests historical departures
- **THEN** historical records can be inspected without changing public eligibility

### Requirement: Explainable v2 matching and base prices
V2 matching SHALL exclude contradictions, include unknown active facts with explicit unknown badges in relaxed mode, and exclude them in strict mode. All constraints SHALL use one offer including owned origins. Comparable IRR SHALL require an evidenced base adult per-person IRR amount, retain price kind/basis/completeness and exclusions, and never convert foreign currencies. Best sorting SHALL rank matched predicate count, exact comparable price, freshness and ascending price with stable identity ties.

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


## MODIFIED Requirements

### Requirement: Same-offer filters
Origin, hotel, stars, meals, duration, transport, departure and price constraints SHALL be satisfied by one associated offer rather than by mixing incompatible options. An identified offer origin SHALL take precedence over product alternative origins; an offer without an identified origin SHALL use product alternatives with the consumer’s existing location matcher.

#### Scenario: Split hotel and meal matches
- **WHEN** one offer has five stars and another has BB but neither has both
- **THEN** a five-star BB query does not match

#### Scenario: Unknown exact departure
- **WHEN** an offer has only a month/window or unknown-year date
- **THEN** it does not match an exact departure day

#### Scenario: Origin and transport ownership
- **WHEN** origin A has a train seven-night offer and origin B has a bus nine-night offer
- **THEN** origin A combined with bus and nine nights does not return origin B’s offer

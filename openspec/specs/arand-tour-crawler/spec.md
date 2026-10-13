# arand-tour-crawler Specification

## Purpose
Define Arand Tour's verified source discovery, fresh-offer qualification, normalized field ownership, and bounded crawler behavior under the shared agency framework.
## Requirements
### Requirement: Arand source discovery and evidence
The Arand provider SHALL discover published tour executions from its verified primary listing families and account for the complete discovered in-scope sitemap graph separately. It SHALL retain source identity and dated listing, detail and sitemap provenance, and SHALL report partial or failed coverage without treating a sitemap entry as a current offer.

#### Scenario: Repeated executions
- **WHEN** a category lists several dated executions of one tour program
- **THEN** each source execution ID is discovered separately and its own date, price and status are retained

#### Scenario: Sitemap-only page
- **WHEN** a tour URL appears in the sitemap but not in a fresh primary listing
- **THEN** it remains an examined candidate with sitemap provenance and is not published solely from indexing

#### Scenario: Interrupted discovery
- **WHEN** a map or category request fails or a budget ends
- **THEN** the frontier and partial coverage remain resumable and no failed listing is certified empty

### Requirement: Arand current-offer qualification
The provider SHALL publish only a fresh listed, future fixed-date execution with a relevant enabled online purchase or reservation choice, a coherent source-owned fare and sufficient exact route, timing, transport and applicable stay facts. It SHALL reject past, sold-out, cancelled, waitlist-only, date-flexible without verified selection, conflicting or unreviewed choices from current publication while archiving their evidence and reasons.

#### Scenario: Fixed domestic trip
- **WHEN** a fresh domestic listing and its matching detail show a future date, enabled purchase control, complete price and reviewed trip facts
- **THEN** the execution can be marked currently offered with its own offer, departure and price

#### Scenario: Mixed-currency quote
- **WHEN** a fixed, fresh trip advertises a source-owned per-person starting amount plus another-currency charge and otherwise passes route, stay and booking checks
- **THEN** each amount is retained in its original currency and a current offer may carry an explicitly partial `from` price, without fabricating a comparable complete IRR fare

#### Scenario: Booking control is waitlist only
- **WHEN** a detail shows only settlement or waitlist choices
- **THEN** it is not classified as presently bookable

#### Scenario: Conflicting source dates
- **WHEN** the listing, detail schedule and program materially disagree on a departure date
- **THEN** the conflict is retained and that execution is excluded pending review

### Requirement: Arand normalized ownership and resource bounds
The provider SHALL emit validated shared bundles through `BaseTravelCrawler`, preserving offer-owned source date, price, meeting point, ordered reviewed itinerary stops, stay and transport facts. Recurring collection SHALL use bounded anonymous HTTP with incremental separate archives and checkpoints; imports and help SHALL not initiate collection.

#### Scenario: Tour execution normalization
- **WHEN** an approved source execution is normalized
- **THEN** its bundle identifies the exact source ID, departure, offer price basis, source evidence and every reviewed ordered stop without borrowing another execution's facts

#### Scenario: Missing narrative interpretation
- **WHEN** a candidate has usable prose but lacks a reviewed route mapping
- **THEN** its raw facts remain archived with `needs_semantic_review` and it is not mislabeled source-unavailable

#### Scenario: Budget or source failure
- **WHEN** a response exceeds byte/time/request bounds or source markup drifts
- **THEN** that unit is failed or pending with a checkpoint while other units and prior captures remain intact

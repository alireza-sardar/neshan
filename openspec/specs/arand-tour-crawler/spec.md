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
The provider SHALL emit validated shared bundles through `BaseTravelCrawler`, preserving offer-owned source date, price, meeting point, ordered reviewed itinerary stops, stay and transport facts. Structured source accommodation groups SHALL become distinct offer-owned options; room-category prices SHALL remain attached to their group, currency, traveler basis and excluded flight or visa costs. Recurring collection SHALL use bounded anonymous HTTP with incremental separate archives and checkpoints; imports and help SHALL not initiate collection.

#### Scenario: Tour execution normalization
- **WHEN** an approved source execution is normalized
- **THEN** its bundle identifies the exact source ID, departure, offer price basis, source evidence and every reviewed ordered stop without borrowing another execution's facts

#### Scenario: Missing narrative interpretation
- **WHEN** a candidate has usable prose but lacks a reviewed route mapping
- **THEN** its raw facts remain archived with `needs_semantic_review` and it is not mislabeled source-unavailable

#### Scenario: Budget or source failure
- **WHEN** a response exceeds byte/time/request bounds or source markup drifts
- **THEN** that unit is failed or pending with a checkpoint while other units and prior captures remain intact

#### Scenario: Multiple accommodation and rate groups
- **WHEN** one detail page publishes a primary hotel table and a distinct labelled table with other hotels and room rates
- **THEN** each group has its own named stays and offer, each room rate retains its category and currency, and no rate or hotel is assigned to the other group

#### Scenario: Additional travel costs
- **WHEN** the source labels an amount as approximate airfare or a separately paid visa charge
- **THEN** it remains a separate typed cost with its original amount and currency and is not presented as a complete package base or converted into another currency

#### Scenario: Unstated stay detail
- **WHEN** a labelled group names hotels but does not state their individual cities or nights
- **THEN** those fields remain unknown instead of inheriting the corresponding cells from a different group

#### Scenario: Unavailable room category
- **WHEN** a room-rate table labels one category «امکان ثبت نام نیست» instead of an amount
- **THEN** that category remains an unavailable source-owned line without a fabricated numeric rate

### Requirement: Arand unified Tours preview mapping
An isolated unified Tours preview SHALL expose only Arand executions that pass the source-specific current-offer classifier through the common offer-level v2 contract. Its agency-owned adapter SHALL declare evidenced filter capabilities, keep the source meeting point separate from an evidenced origin city, preserve reviewed destination stops in order, and classify fixed dates, duration, transport, stays, price basis and availability without guessing unsupported facts. Mixed-currency starting prices SHALL retain each advertised amount and currency, distinguish package room rates from additional travel costs, SHALL be marked partial where the payable total is not stated, and SHALL NOT become a comparable IRR total. Live quote SHALL remain unsupported. The common Mini App SHALL render Arand from registry metadata without an Arand-specific UI branch.

#### Scenario: Qualified fixed departure
- **WHEN** a fresh Arand listing, detail and enabled reservation choice qualify a reviewed execution
- **THEN** the preview search exposes its own offer, fixed date, exact meeting point, ordered route and source-owned price with Arand's Persian agency name

#### Scenario: Unknown meeting-point city
- **WHEN** the source evidence does not name a city for an exact boarding address
- **THEN** the preview keeps origin.city null, retains the verbatim meeting_point and treats an origin-city filter as unknown rather than as Tehran

#### Scenario: Explicit visited province or country
- **WHEN** an Arand detail explicitly labels a reviewed province or country as visited
- **THEN** the preview exposes that region as a destination filter fact with source provenance, separately from the ordered route stops; ambiguous labels stay unresolved

#### Scenario: Mixed-currency starting fare
- **WHEN** a qualified foreign execution advertises a package room rate plus separately stated airfare or visa costs in IRR, USD or EUR
- **THEN** the preview retains each original amount and basis, labels the total as partial/from and excludes it from comparable IRR price filtering

#### Scenario: Half-day program
- **WHEN** an evidenced Arand execution says 0.5 day and zero nights
- **THEN** the shared day-trip calendar bucket is used while the original fractional duration text remains retained

#### Scenario: Isolated preview
- **WHEN** Arand is enabled with `ARAND_TOURS_PREVIEW=1` in a private worktree and its projection is rebuilt in a private catalog copy
- **THEN** Arand appears in v2 meta, search, facets and detail beside the other enabled agencies while the shared catalog, deployed service and v1 contract remain unchanged

#### Scenario: Preview disabled by default
- **WHEN** `ARAND_TOURS_PREVIEW` is absent
- **THEN** Arand's crawler remains registered but its v2 offers are excluded without deleting any stored rows

# tour-current-availability Specification

## Purpose

Admit only tours supported by fresh positive main-list evidence while excluding sold-out and expired offers.
## Requirements
### Requirement: Main-list positive card
Current eligibility SHALL require a titled visible main-list card with an enabled primary-site package link or enabled online booking control carrying actual origin/destination codes.

#### Scenario: Europe package card
- **WHEN** a visible Europe card has an enabled /tours/item/ link and positive qualifying availability evidence
- **THEN** the offer can qualify

#### Scenario: Portugal empty list
- **WHEN** a successful Portugal main-list check returns the explicit no-results state
- **THEN** no current Portugal offer is invented

#### Scenario: Generic search modal
- **WHEN** a category has a search modal, SEO text or navigation links but no qualified main-list card
- **THEN** those elements cannot qualify a tour

### Requirement: All exact origins and expansion
Availability audits SHALL visit all distinct native source airport options and expand main-list results before and after checking the upcoming filter.

#### Scenario: Same city distinct airport text
- **WHEN** two origin options share a city code but differ in source airport text
- **THEN** both exact options are audited

#### Scenario: Source pagination hides card
- **WHEN** a card is temporarily hidden by city selection or pagination
- **THEN** that hiding alone is not treated as sold-out evidence

### Requirement: Native filter submission
A successful native upcoming audit SHALL check the filter and submit its actual on value for the exact origin, recognizing a successful card list or explicit empty response.

#### Scenario: Wrong filter request
- **WHEN** the response follows a request without upcomingTours=on or with another origin
- **THEN** it does not certify the native checked filter for this origin

#### Scenario: Incomplete audit
- **WHEN** HTTP fails, markup is unrecognized or expansion is incomplete
- **THEN** the category cannot certify new current membership

### Requirement: Independent positive availability
Enabled main-list cards SHALL qualify through positive native upcoming results, explicit current/future year-qualified schedules, flexible-date booking, or explicit individual-package tags.

#### Scenario: Empty native filter with future card
- **WHEN** the checked filter is empty but an unfiltered card publishes future year-qualified China dates
- **THEN** the future card remains eligible through its independent schedule evidence

#### Scenario: Flexible domestic booking
- **WHEN** an enabled card carries data-tour-package-search=1 with actual origin/destination codes
- **THEN** it can qualify without a fixed departure date

#### Scenario: Unknown active package
- **WHEN** a reachable package has no qualifying schedule, flexible booking, individual tag or positive native result
- **THEN** reachability alone does not qualify it

### Requirement: Closed and past fixed override
Sold-out/disabled cards and cards whose published fixed dates are all past SHALL be excluded even when another apparent action or native filter is positive.

#### Scenario: Sold-out enabled link
- **WHEN** a visible card has a working link but says تکمیل ظرفیت
- **THEN** it is excluded

#### Scenario: Past fixed date
- **WHEN** all explicit fixed departures are before today
- **THEN** the card is excluded rather than rescued by an individual tag

### Requirement: Current listing normalization
Only completed current-sitemap category audits using published_availability_v4 with native checking and positive classified membership SHALL establish currently offered catalog status.

#### Scenario: Legacy membership
- **WHEN** an old archive or incomplete origin audit contains a package
- **THEN** it does not establish current availability

#### Scenario: Fresh card overrides old details
- **WHEN** fresh card departures are future but archived detail departures are past
- **THEN** the fresh published schedule takes precedence with source provenance

### Requirement: App freshness gate
The public tour browser SHALL require positive current status, current listing URLs and a timezone-aware listing check aged between zero and 86400 seconds.

#### Scenario: Stale record
- **WHEN** the most recent check is older than 24 hours
- **THEN** the tour disappears from search, facets and direct detail access

#### Scenario: Malformed or future check
- **WHEN** the check is missing, naive, invalid or future-dated
- **THEN** the record is not admitted

### Requirement: Published offer distinction
Current-tour responses SHALL label published availability as requiring agency confirmation rather than confirmed seat/hotel inventory.

#### Scenario: Eligible current tour
- **WHEN** a positively qualified offer is displayed
- **THEN** confirmation requirements remain and availability_confirmed is false

### Requirement: New agency current-offer classification
Each new agency crawler intended to supply current Tours SHALL define and test a source-specific positive current-offer classifier from freshly checked primary-site listing and corresponding offer evidence. A current offer SHALL require an enabled booking path with a year-qualified future departure or a working flexible-date selection for its exact source scope, or another independently verified source signal of current package availability, with all applicable published fixed departures checked for expiry. A visible page, updated timestamp, historical catalog membership, generic contact link or old price SHALL NOT establish current status. Explicit sold-out, cancelled, disabled or all-fixed-dates-past evidence SHALL exclude that offer; unknown, failed or incomplete checks SHALL remain noncurrent. Rejected and historical observations SHALL be retained separately with reason and provenance rather than silently deleted or published as bookable inventory. An agency-declared registration channel with a matching tour-owned enabled action plus fresh per-tour listing, future timing and positive product or equivalent offer evidence SHALL count as an independently verified registration signal, while its capacity remains unconfirmed. Classifiers SHALL assess each offer from its evidence rather than append unconditional family-wide rejection reasons.

#### Scenario: Historical page with recent update
- **WHEN** a reachable tour page shows a recent page-update timestamp but no qualifying future or flexible travel selection
- **THEN** its update time remains publication metadata and it is not classified as a current offer

#### Scenario: Sold-out or past choice
- **WHEN** the source marks a choice sold out or all its explicit fixed departures are in the past
- **THEN** that choice is excluded from current discovery and need not receive a routine detail refresh while its prior evidence remains archived

#### Scenario: Independent future evidence
- **WHEN** a completed native upcoming-filter check is empty but a fresh enabled source listing independently shows an exact future departure or verified flexible booking for the same offer
- **THEN** that positive evidence remains eligible unless explicit negative status overrides it

#### Scenario: Incomplete refresh
- **WHEN** a listing request fails, markup drifts or pagination stops before a complete check
- **THEN** no new current membership is certified from that incomplete run, prior snapshots remain preserved and the run reports partial or unknown status

#### Scenario: Published offer versus confirmed inventory
- **WHEN** a source publishes a currently selectable tour without a date/party-specific inventory response
- **THEN** the offer may be labeled current but seat, hotel and final price confirmation remain unknown and are not represented as confirmed booking inventory

#### Scenario: Verified agency registration channel
- **WHEN** an agency declares Telegram as its tour-registration channel and a fresh future unsold listed tour has a matching enabled tour-owned CTA and coherent offer evidence
- **THEN** the offer can be published as requiring capacity confirmation, without asserting available seats

#### Scenario: Footer contact alone
- **WHEN** only a site-wide contact link exists and the tour lacks its own positive status or registration action
- **THEN** the tour remains noncurrent


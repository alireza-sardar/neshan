## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: Progressive product option cards
Unified v2 search SHALL present one card per agency-owned sellable product identity after evaluating every active filter against one coherent offer. A reviewed dynamic package family MAY supply a shared card identity only for one exact route and stay length; otherwise the normalized product identity SHALL be used. Card summaries SHALL report matching offer count, current departure count/range, accommodation count/star range and the minimum comparable price owned by a matching offer. Detail SHALL progressively expose source-owned departure, accommodation, transport and price relationships without listing the full matrix on the card or combining values from different offers.

#### Scenario: Dynamic package card
- **WHEN** one agency publishes many four-night offers for the same exact origin and destination across dates, hotels and rooms
- **THEN** search returns one compact four-night card whose counts and minimum price are derived from matching owned offers, while a seven-night family remains a separate card

#### Scenario: Fixed product choices
- **WHEN** a fixed tour product has several departures, accommodation choices or room rates
- **THEN** it retains its product card and exposes those owned choices through the same option component

#### Scenario: Active filters constrain summary
- **WHEN** date, star, price or origin filters match only a subset of a card's offers
- **THEN** its minimum price and matched-option count are computed from that subset without borrowing another offer's facts

#### Scenario: Single choice degrades to facts
- **WHEN** a product has one eligible offer or an axis has one value
- **THEN** detail shows the value as a fact and does not require a redundant selector

### Requirement: Bounded authenticated option exploration
The v2 API SHALL provide an authenticated, CSRF-protected product-options operation that accepts inherited search filters, a date-first or hotel-first direction, exact selected axis values, deterministic sort and a bounded cursor. It SHALL return contextual axis values with counts and minimum comparable prices plus a page of coherent offer summaries. Page size SHALL be at most 20, response payload SHALL be bounded, and cursors SHALL be request- and catalog-version-bound. The response SHALL preserve original price currencies/components, price kind/basis, availability, observation time and public source link without raw source data.

#### Scenario: Date selects hotels
- **WHEN** a user selects a departure date
- **THEN** the accommodation page contains only hotels, rooms and boards owned by current offers applicable to that date

#### Scenario: Hotel selects dates
- **WHEN** a user switches to hotel-first and selects an accommodation
- **THEN** the date axis contains only dates with current offers for that accommodation and their owned minimum prices

#### Scenario: Lazy accommodation page
- **WHEN** a date has more than 20 compatible accommodations
- **THEN** the first response contains at most 20 rows and a deterministic next cursor for the remaining rows

#### Scenario: Catalog changes during option paging
- **WHEN** an option cursor is reused after the catalog version changes
- **THEN** the API returns the existing catalog-changed response instead of mixing snapshots

#### Scenario: Mixed currencies remain separate
- **WHEN** one selected offer has IRR and USD components
- **THEN** the option and final summary preserve both components and do not convert or sum them

### Requirement: Accessible bidirectional option browser
The shared RTL Mini App SHALL render a scrollable Jalali date strip, a lazy accommodation list and an exact selected-offer summary using existing semantic tokens and Persian display digits. Users SHALL be able to start with a date or accommodation, sort/filter accommodations, and open the public source through a sticky summary bar. Selection SHALL survive detail navigation in the URL hash. Changing an axis SHALL retain the dependent selection only if the API confirms compatibility, otherwise clear it and announce the reason. Loading, empty and retry states SHALL be explicit, and touch targets SHALL be at least 44 px.

#### Scenario: Date-first interaction
- **WHEN** a date chip is chosen on a multi-date product
- **THEN** the hotel list loads for that date and the chosen offer summary updates without horizontal page overflow

#### Scenario: Hotel-first interaction
- **WHEN** the user chooses «اول هتل را انتخاب کنید» and selects a hotel
- **THEN** only compatible dates and their prices are shown using the same relationship data

#### Scenario: Dependent choice disappears
- **WHEN** the selected hotel has no offer on a newly selected date
- **THEN** the hotel selection clears and the interface states that another hotel must be chosen

#### Scenario: Empty date
- **WHEN** no current accommodation remains for a selected date
- **THEN** the interface says «برای این تاریخ هتلی موجود نیست — تاریخ دیگری انتخاب کنید»

#### Scenario: Share and back restoration
- **WHEN** a product, date and hotel selection is encoded in the hash and the detail is reopened or restored
- **THEN** the UI requests and restores only valid current selections and preserves the result-list scroll position

### Requirement: Source-owned traveler party calculator
After a departure is selected, the shared option detail SHALL show exactly the traveler price rows owned by current offers for that departure and selected accommodation. Each row SHALL retain its source label, traveler category, age range, bed and occupancy facts and known per-person currency components. The client SHALL calculate each currency total as the sum of selected count multiplied by its owned unit component, without conversion or a source request. It SHALL require at least one adult, enforce coherent known date capacity, show the price kind and observation time, and offer an expandable per-type calculation breakdown.

#### Scenario: Mixed-currency party total
- **WHEN** selected traveler rows contain IRR and USD unit components
- **THEN** the live total shows summed toman and dollar parts separately in a stable order and never reads a currency-rate endpoint

#### Scenario: Source traveler semantics
- **WHEN** child, infant, twin-room and single-room rows publish age, bed or occupancy facts
- **THEN** the steppers show those source-owned labels and facts without merging distinct traveler rows

#### Scenario: Adult and capacity validation
- **WHEN** the party has no adult or its total count would exceed a coherent known date capacity
- **THEN** the calculator marks the party invalid and prevents that increment from becoming the displayed valid total

#### Scenario: Fixed-party package price
- **WHEN** a source price line is explicitly tied to a fixed two-adult search and has no independently priced traveler rows
- **THEN** the calculator is disabled and explains that another party composition must be confirmed on the agency site

#### Scenario: No interaction-time source request
- **WHEN** a traveler count changes
- **THEN** the total is recomputed from the authenticated catalog response without calling the source website or any currency-rate endpoint

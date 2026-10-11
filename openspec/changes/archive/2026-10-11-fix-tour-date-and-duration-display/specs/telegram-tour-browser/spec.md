## ADDED Requirements

### Requirement: Clear date provenance labels
Tour details SHALL distinguish converted source calendar dates, derived published-window boundaries and return estimates based on nights. They SHALL retain unique original schedule text and avoid describing estimates or window boundaries as confirmed flight dates.

#### Scenario: Explicit Jalali departure
- **WHEN** a departure date was converted from a valid year-qualified Jalali source date
- **THEN** the displayed departure identifies the calendar conversion and the original schedule is available

#### Scenario: Estimated return
- **WHEN** a return was computed from the departure plus published nights
- **THEN** the displayed return says it is an estimate based on nights and does not confirm flight timing

#### Scenario: Published seasonal window
- **WHEN** dates were derived as endpoints of a published month or season
- **THEN** they appear as window boundaries and are not presented as exact departure dates

#### Scenario: Unknown date mechanism
- **WHEN** a derived date has no recognized conversion method or only yearless source text exists
- **THEN** the UI uses cautious source-derived wording or original text without implying a validated calendar conversion

### Requirement: Nonredundant duration summaries
The general trip summary SHALL omit unnamed variant durations equal to the main duration and show each remaining distinct name/duration fact once, preserving named options, genuinely different durations and all hotel/offer associations.

#### Scenario: Kusadasi hotel variants
- **WHEN** ten unnamed hotel variants share the main six-night/seven-day duration
- **THEN** the general trip summary shows that duration once and hotel/price choices remain available

#### Scenario: Different duration option
- **WHEN** a variant has a different duration or a meaningful name
- **THEN** its distinct summary fact remains visible without duplicate identical labels

#### Scenario: Equivalent localized text
- **WHEN** repeated duration facts differ only in Persian/Arabic digits or whitespace
- **THEN** those equivalent facts are deduplicated

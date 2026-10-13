## ADDED Requirements

### Requirement: Arand unified Tours preview mapping
An isolated unified Tours preview SHALL expose only Arand executions that pass the source-specific current-offer classifier through the common offer-level v2 contract. Its agency-owned adapter SHALL declare evidenced filter capabilities, keep the source meeting point separate from an evidenced origin city, preserve reviewed destination stops in order, and classify fixed dates, duration, transport, stays, price basis and availability without guessing unsupported facts. Mixed-currency starting prices SHALL retain each advertised per-person amount and currency, SHALL be marked partial, and SHALL NOT become a comparable IRR total. Live quote SHALL remain unsupported. The common Mini App SHALL render Arand from registry metadata without an Arand-specific UI branch.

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
- **WHEN** a qualified foreign execution advertises an IRR part plus a mandatory USD or EUR part
- **THEN** the preview retains both original amounts and any separately stated mandatory charge, labels the fare as partial/from and excludes it from comparable IRR price filtering

#### Scenario: Half-day program
- **WHEN** an evidenced Arand execution says 0.5 day and zero nights
- **THEN** the shared day-trip calendar bucket is used while the original fractional duration text remains retained

#### Scenario: Isolated preview
- **WHEN** Arand is enabled with `ARAND_TOURS_PREVIEW=1` in a private worktree and its projection is rebuilt in a private catalog copy
- **THEN** Arand appears in v2 meta, search, facets and detail beside the other enabled agencies while the shared catalog, deployed service and v1 contract remain unchanged

#### Scenario: Preview disabled by default
- **WHEN** `ARAND_TOURS_PREVIEW` is absent
- **THEN** Arand's crawler remains registered but its v2 offers are excluded without deleting any stored rows

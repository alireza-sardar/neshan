## ADDED Requirements

### Requirement: Dynamic-price confirmation label
The common Tours UI SHALL render a non-guaranteed per-person source price as a
time-sensitive price with a source confirmation link, without exposing source
API keys or agency-specific UI branches.

#### Scenario: Non-guaranteed package rate
- **WHEN** an offer's normalized price is marked non-guaranteed
- **THEN** its card can identify that the price may change and link to the public source page

### Requirement: Cached-rate confirmation context
The common Tours UI SHALL show the cached observation time and a public source
confirmation link for a dynamic offer. Selecting dates, hotels, rooms or a
cached traveller-price row SHALL use the application API only and MUST NOT
send a request to an agency source.

#### Scenario: Cached offer selection
- **WHEN** a traveller changes between cached options in a tour detail
- **THEN** the UI renders the stored option facts and does not initiate an agency-network request

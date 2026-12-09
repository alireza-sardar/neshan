## ADDED Requirements

### Requirement: Combined cached agency preview

The preview SHALL present Alibaba, Eligasht and the currently published agencies
through the same agency-neutral card and option-detail components. User
interaction SHALL read only cached catalog/projection data and SHALL NOT call an
agency website or API.

#### Scenario: Eligasht option relationships remain linked

- **WHEN** a user selects an Eligasht date, hotel, room or flight in the preview
- **THEN** the displayed price and flight facts come from the matching cached
  option relationship, not from an unrelated row or a new agency request

#### Scenario: All preview agencies remain selectable

- **WHEN** the agency filter is opened
- **THEN** all six populated agencies and their current preview counts are shown
  through the same filter behavior

#### Scenario: Preview does not leak horizontal overflow

- **WHEN** any required mobile preview state is captured
- **THEN** document scroll width equals client width in both light and dark themes

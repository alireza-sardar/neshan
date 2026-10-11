## ADDED Requirements

### Requirement: Stable hotel star ratings
Tour cards and hotel detail headings SHALL display known hotel star counts in Persian digits beside a consistently aligned star symbol. Each number/star pair SHALL retain its visual order and stay together when surrounding hotel names mix RTL/LTR text or wrap. Rating values, name spelling and associated choices SHALL remain unchanged, and an accessible Persian rating label SHALL be available.

#### Scenario: English and Persian hotel names
- **WHEN** a card or detail shows English, Persian or mixed-language hotel names with known stars
- **THEN** each Persian count and its star stay adjacent in the same visual order, independent of name direction

#### Scenario: Narrow screen wrapping
- **WHEN** long hotel names wrap on a narrow mobile screen
- **THEN** the complete number/star pair remains on one line without horizontal overflow

#### Scenario: Unknown and zero rating
- **WHEN** a hotel's stars are absent or explicitly zero
- **THEN** absent stars are omitted and a supplied zero remains distinct from missing data

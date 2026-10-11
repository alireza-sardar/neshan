## ADDED Requirements

### Requirement: Semantic detail price units
Detail price components SHALL retain original amount/text and use explicitly published currency text or recognized currency icons. Missing/conflicting units SHALL remain unknown; wrapper names SHALL not supply an absent currency.

#### Scenario: Detail amount with toman icon
- **WHEN** a detail component contains an amount and `icon-toman` with no unit paragraph
- **THEN** the component records toman with icon evidence and preserves the original amount/text

#### Scenario: Detail unit conflict
- **WHEN** explicit currency text conflicts with its currency icon
- **THEN** no unambiguous currency is invented

### Requirement: Hotel and program section fidelity
Archived detail entities SHALL distinguish hotel introductions from daily program blocks by their source section, retaining every program entry in source order.

#### Scenario: Shared content class
- **WHEN** hotel and program sections both use `.pi-content`
- **THEN** only hotel-section blocks become hotels and program blocks retain their titles/descriptions as program entries

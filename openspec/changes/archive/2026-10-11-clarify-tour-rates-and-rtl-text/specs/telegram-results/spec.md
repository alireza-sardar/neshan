## ADDED Requirements

### Requirement: Mixed-direction result text fidelity
Shared dynamic result descriptions and list items SHALL preserve source characters and logical order while isolating Latin phrases and numeric expressions inside the Persian RTL interface, using safe text nodes and RTL list alignment.

#### Scenario: Mixed review or detail list
- **WHEN** a result description/list contains English phrases, Persian prose, numbers or literal HTML-like characters
- **THEN** the source text remains literal and readable with stable number/phrase order and no horizontal overflow

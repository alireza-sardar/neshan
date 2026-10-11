## ADDED Requirements

### Requirement: Evidenced category rate context
Category offers SHALL normalize explicitly captured price units with original-unit evidence, preserve published price labels, and retain category provenance without assigning absent hotel/traveler context. Known starting prices SHALL retain starting-price semantics; unknown amounts/units SHALL not become exact rates.

#### Scenario: Repeated starting advertisement
- **WHEN** three category occurrences advertise the same package starting at a known toman amount without a hotel name
- **THEN** three evidenced category observations remain, normalized to IRR with the factor of ten, labelled as starting prices and unbound to hotels/traveler basis

#### Scenario: Zero and unknown
- **WHEN** a captured amount is explicitly zero or missing
- **THEN** zero remains a known amount and missing amounts remain unpriced

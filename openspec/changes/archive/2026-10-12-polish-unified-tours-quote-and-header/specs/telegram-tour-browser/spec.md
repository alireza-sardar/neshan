## ADDED Requirements

### Requirement: Unified quote form uses a bounded Jalali travel range
The unified Tours quote form SHALL collect departure and return through one Jalali range picker, display Persian digits, and submit ISO `start_date` and `end_date` in the existing quote request structure. The picker SHALL enforce the selected offer's `quote_inputs.constraints` for the departure horizon and minimum and maximum nights. Traveler-number fields SHALL display Persian digits while accepting Persian, Arabic, and Latin digit entry.

#### Scenario: Valid quote range
- **WHEN** a user selects departure and return dates allowed by the selected offer and submits a valid party
- **THEN** the form displays the Jalali range and sends the corresponding ISO dates and unchanged party structure to the quote endpoint

#### Scenario: Invalid quote range
- **WHEN** a user tries to select a past or out-of-horizon departure, or a return outside the allowed night range
- **THEN** the picker prevents application of that range and does not submit a quote request

#### Scenario: Flexible numeric entry
- **WHEN** a user enters traveler counts using Latin, Arabic, or Persian digits
- **THEN** the form displays Persian digits and submits the same numeric counts after validation

### Requirement: Unified tab source badge matches the active section
The unified Tours tab SHALL hide the Map source badge while Tours is active and SHALL restore the badge when the Map tab is active. The legacy Tours controller SHALL retain its existing behavior.

#### Scenario: Switching between unified Tours and Map
- **WHEN** a user opens the unified Tours tab and then returns to Map
- **THEN** the Map source badge is absent on Tours and visible again on Map

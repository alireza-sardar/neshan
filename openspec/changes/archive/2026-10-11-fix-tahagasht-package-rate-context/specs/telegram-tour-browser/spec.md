## MODIFIED Requirements

### Requirement: Category advertisement provenance
Unbound category advertisements SHALL identify themselves as category observations of the package, display the original price label and evidenced currency, and link to their originating category page. The app SHALL not imply that repeated category occurrences represent different hotels or confirmed inventory. Category observations SHALL use an advertisement heading distinct from unresolved detail hotel rates, retaining explicit unknown hotel/room and traveler context.

#### Scenario: Three Kusadasi category pages
- **WHEN** the same starting-price advertisement was captured on Kusadasi, Turkey and outbound-tour pages
- **THEN** each displayed occurrence identifies its category provenance and starting-price label without inventing a hotel or per-person/per-room basis

#### Scenario: Detail table and category advertisements
- **WHEN** a package has a hotel-bound detail table and repeated unbound category starting prices
- **THEN** the detail identifies its hotels and each category price is clearly identified as an advertisement, without implying a failed hotel extraction

# geographic-scoping Specification

## Purpose

Resolve local geographic catalogs and enforce explicitly selected approximate areas.

## Requirements
### Requirement: Iran province identity
The system SHALL resolve all 31 bundled Iranian provinces through supported Persian/English aliases to the same canonical province identity.

#### Scenario: Bilingual resume
- **WHEN** Tehran and تهران select the same query and policy
- **THEN** they resolve to one province checkpoint

#### Scenario: Unknown province
- **WHEN** an unsupported or ambiguous province is requested
- **THEN** the request is rejected before Chrome access

### Requirement: Country-scoped regions
Google searches SHALL resolve countries and regions locally, restricting region aliases to the selected country.

#### Scenario: Canadian province
- **WHEN** country Canada and province Ontario are supplied
- **THEN** Ontario resolves within Canada

#### Scenario: Wrong parent
- **WHEN** country US and province Ontario are supplied
- **THEN** validation rejects the combination

### Requirement: Offline area catalogs
Area listings SHALL be available without Chrome or geocoding credentials, exposing source codes, names, region kinds and parent countries.

#### Scenario: Global catalog
- **WHEN** countries or France main regions are listed offline
- **THEN** the bundled catalog is returned with main regional groups and source limitations

### Requirement: Coordinate masks
Search exports SHALL retain only coordinates inside the selected polygon and any narrowing bbox, including polygon holes and disjoint/date-line components.

#### Scenario: Neighbor inside rectangle
- **WHEN** a Karaj coordinate falls within the Tehran bounding rectangle but outside its polygon
- **THEN** it is excluded from the Tehran province output

#### Scenario: Narrowing bbox
- **WHEN** a bbox does not intersect the selected polygon
- **THEN** validation rejects the scope

### Requirement: Worldwide roots
Worldwide Google discovery SHALL plan catalog country roots, deduplicate overlapping observations and report remaining country/tile work.

#### Scenario: Small country retained
- **WHEN** a worldwide queue is constructed
- **THEN** small source areas receive roots as well as large countries

#### Scenario: World budget stop
- **WHEN** the budget ends before all country roots are reached
- **THEN** pending work remains resumable and exhaustive coverage is false

### Requirement: Boundary honesty
The system SHALL identify approximate bundled boundaries and retain their revision/hash in checkpoint compatibility checks.

#### Scenario: Changed boundary
- **WHEN** a saved checkpoint boundary differs from the requested boundary
- **THEN** ordinary resume is rejected rather than silently mixing scopes


# agency-framework Specification

## Purpose

Register agency-specific collectors behind shared discovery, normalization and command contracts.

## Requirements
### Requirement: Agency command dispatch
The shared CLI SHALL list registered agencies and forward only each agency's supported command arguments without mutating global argv.

#### Scenario: Unknown agency
- **WHEN** an unregistered agency slug is supplied
- **THEN** an explicit error lists available registration choices

#### Scenario: Command help
- **WHEN** a registered command is invoked with --help
- **THEN** help completes without browser or database collection work

### Requirement: Provider contract validation
Registered providers SHALL supply stable agency/capability identity, discovery, collection and validated normalization, rejecting another agency's references or bundles.

#### Scenario: Incomplete provider
- **WHEN** a subclass lacks a required abstract method
- **THEN** it cannot be instantiated

#### Scenario: Cross-agency output
- **WHEN** a provider emits a tour for a different agency
- **THEN** validation rejects it

### Requirement: Agency archive isolation
Each agency SHALL use its own archive path and accept an explicit database override while preserving the Tahagasht legacy default.

#### Scenario: Alternate data root
- **WHEN** TRAVEL_CRAWL_DATA_DIR is set
- **THEN** agency archives and the shared catalog use their configured separate paths

### Requirement: Resumable normalization events
Imports SHALL emit started/saved/skipped/failed/finished events and retry failed items while skipping unchanged complete input with a matching normalizer version.

#### Scenario: One item failure
- **WHEN** normalization fails for one discovered tour
- **THEN** the failed checkpoint/event is retained and later tours can proceed

#### Scenario: Changed normalizer
- **WHEN** source input is unchanged but normalizer version increases
- **THEN** the bundle is normalized again

### Requirement: Explicit unsupported capabilities
Live refresh and package quotation SHALL be reported unsupported where a provider has not implemented them.

#### Scenario: Tahagasht package quote
- **WHEN** an exact package quote is requested from the current Tahagasht provider
- **THEN** status unsupported is returned rather than a fabricated quote


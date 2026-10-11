# openspec-workflow Specification

## Purpose

Require reviewable OpenSpec artifacts for every future project change and keep canonical behavior synchronized with verified work.
## Requirements
### Requirement: Artifact-first changes
Every new feature or system change SHALL create a named OpenSpec change or update the relevant active change before implementation, including bugs, refactors, configuration, schema/data and documentation changes.

#### Scenario: Availability correction
- **WHEN** a developer changes eligibility for published tour offers
- **THEN** the proposal, appropriate availability/UI deltas, design and tasks are created or updated before behavior code

#### Scenario: Small correction
- **WHEN** a one-line system fix is requested
- **THEN** a concise workflow records its scope and verification without an exemption

#### Scenario: Read-only investigation
- **WHEN** a developer only inspects source or investigates a question
- **THEN** no implementation change is made and a new change folder is not required

### Requirement: Complete planning artifacts
A change SHALL record motivation/scope, relevant behavior specs, implementation design and numbered tasks, using installed CLI instructions and canonical specs as context.

#### Scenario: Modify existing contract
- **WHEN** a requirement already exists in canonical specs
- **THEN** a MODIFIED delta contains the complete updated requirement and retained scenarios

#### Scenario: No behavior change
- **WHEN** a refactor or documentation correction preserves behavior
- **THEN** the workflow records preserved contracts and verification without inventing behavior; any no-spec mode must be supported by the installed schema/version

### Requirement: Coherent evolving plan
Changed requirements or implementation discoveries SHALL be reflected in the active artifacts before dependent implementation continues.

#### Scenario: Same intent refined
- **WHEN** a source layout discovery changes the planned extraction method
- **THEN** design/tasks and affected scenarios are updated in the same change

#### Scenario: Different intent
- **WHEN** new independently shippable work is added
- **THEN** it receives its own named change

### Requirement: Verification evidence
Tasks SHALL be checked only when their work is complete, with relevant test/manual evidence and limitations recorded before claiming implementation completion.

#### Scenario: Live audit blocked
- **WHEN** a required live check cannot run because Chrome is busy
- **THEN** it is reported as deferred rather than passed

#### Scenario: Documentation adoption
- **WHEN** existing behavior is retroactively specified
- **THEN** the evidence distinguishes reviewed/tested existing behavior from newly implemented policy

### Requirement: Validated canonical synchronization
Completed changes SHALL pass strict structural validation and synchronize deltas into canonical specs before normal archival; unresolved implementation or required verification SHALL remain active.

#### Scenario: Completed feature
- **WHEN** all required work and checks pass
- **THEN** normal archive preserves the artifacts and canonical specs describe the delivered behavior

#### Scenario: Incomplete task
- **WHEN** a required task remains unchecked
- **THEN** the change is not represented as completed

### Requirement: Durable policy ownership
The mandatory workflow rule SHALL remain in root repository instructions and project context outside generated files/legacy marker blocks.

#### Scenario: Generated skills refresh
- **WHEN** OpenSpec-generated integration files are later regenerated
- **THEN** the root project rule and project artifacts remain durable


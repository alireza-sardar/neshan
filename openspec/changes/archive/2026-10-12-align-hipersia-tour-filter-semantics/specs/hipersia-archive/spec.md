## ADDED Requirements

### Requirement: Hipersia filter fact ownership
Hipersia normalization SHALL expose source-owned fixed exact departure applicability, duration, origin and transport on the originating offer while retaining alternatives separately. Explicit member meal labels SHALL map to the shared BB/HB/FB/AI/UAI/UI/RO vocabulary only when unambiguous, retaining original labels and unknown unsupported codes. Dates, durations, transport and meals SHALL NOT be borrowed from another source group. Days SHALL NOT supply unstated nights, and windows/on-request/yearless schedules SHALL NOT pass exact-day filters. Source location names SHALL use shared text normalization without invented city/airport codes or bilingual aliases.

#### Scenario: Owned future fixed date
- **WHEN** a rate's authored group or explicit reference owns a year-qualified exact departure
- **THEN** its departure scope is specified and the shared exact-day filter can select that rate without selecting another group's rate

#### Scenario: Owned transport and duration
- **WHEN** two source groups publish different transport, origin or duration facts with their rates
- **THEN** each rate retains its own unambiguous facts and a combined filter cannot borrow the other group's transport or nights

#### Scenario: Member meals and unknowns
- **WHEN** one member publishes an explicit breakfast-only meal label and another has no meal or an unsupported label
- **THEN** only the explicit breakfast-only member maps to BB, unknown codes remain absent with original text retained, and a BB filter cannot assume meals for the other member

#### Scenario: Unbound or imprecise facts
- **WHEN** a price lacks an evidenced group association or its schedule is on-request, yearless or a window
- **THEN** it retains uncertainty rather than passing filters by globally borrowed values or invented exact days

#### Scenario: Duration absent from another authored group
- **WHEN** only one of multiple authored groups states a duration
- **THEN** that duration stays on its owned variant, the product-wide duration remains unknown and another group's offer cannot pass a nights filter using it

### Requirement: Hipersia Tours congruence evidence
The Hipersia audit SHALL report each existing Tours filter and detail field's normalized mapping, source support and unknowns using sanitized saved-record evidence and scoped attached-browser checks. Hipersia SHALL preserve valid grouped fractional monetary amounts as decimal strings, original units/conversion evidence, source price/date ownership and current-only eligibility without enabling the agency. Unlabeled traveler/room prices SHALL NOT become comparable adult double-room rates, and generic published membership SHALL NOT become positive current availability. Unqualified publication timestamps and URLs SHALL remain separately evidenced publication metadata rather than populate current listing check/URL fields.

#### Scenario: Grouped fractional toman amount
- **WHEN** a scoped Hipersia price publishes 1,234.50 toman
- **THEN** its amount is 12345.00 IRR as a decimal string with original text and factor ten retained, while malformed grouping remains unknown

#### Scenario: Published mixed or unspecified rate
- **WHEN** saved Hipersia rates have mixed currencies or lack adult double-room context
- **THEN** the audit reports those components and the comparable price filter remains unsupported for them

#### Scenario: Native listing without current qualification
- **WHEN** a native list publishes a reachable tour without qualifying current availability
- **THEN** the audit retains publication time/URLs separately, currently_offered and listing_checked_at remain unknown, current_listing_urls remains empty and the Mini App gate rejects the record

#### Scenario: Pending onboarding
- **WHEN** the audit is completed with unsupported source facts
- **THEN** the report identifies the limitations and explicit code/spec/deployment prerequisites for a later owner-approved enablement without changing Tahagasht UI behavior

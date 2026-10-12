## ADDED Requirements

### Requirement: Agency-neutral unified Tours presentation
The unified v2 Tours UI SHALL use agency IDs only as data keys and SHALL obtain displayed agency names from meta `agencies[].name_fa`. Preview failure demonstrations SHALL select their affected agency from preview fixture data. Runtime Tours JavaScript SHALL contain no registered agency slug or Persian agency name.

#### Scenario: Agency label from meta
- **WHEN** a result or warning identifies an agency whose meta row has `name_fa`
- **THEN** the card, detail, filter and warning display that Persian meta name without a hard-coded or result-payload agency name

#### Scenario: Missing agency metadata
- **WHEN** a result or warning references an agency absent from loaded meta
- **THEN** the UI displays a neutral agency label rather than an ID or an unverified alternate name

#### Scenario: Preview agency failure
- **WHEN** a preview fixture marks any agency unavailable or stale
- **THEN** only the fixture-selected agency is filtered or marked stale, and the warning uses its meta name

## MODIFIED Requirements

### Requirement: Explainable offer cards and details
Offer cards SHALL identify agency, trip kind, ordered route or meeting point, date kind, duration, transport, price kind/basis, availability, match/unknown reasons and freshness. Details SHALL preserve applicable offer choices, itinerary, hotels and services when supplied, and SHALL expose live quotation only for supported offers. Image visibility SHALL be based only on image presence and `image.generic`, regardless of agency identity.

#### Scenario: Relaxed match with unknown stars
- **WHEN** a relaxed result has unknown stars
- **THEN** its card explains that the agency did not publish that filter fact

#### Scenario: Long route
- **WHEN** a route has more than the compact card can show
- **THEN** the complete evidenced source order remains available through an expansion control

#### Scenario: Generic or missing image
- **WHEN** an offer image is missing or explicitly marked generic
- **THEN** the card omits the image region; otherwise a lazy-loaded 16:9 thumbnail no taller than 140 px is shown

#### Scenario: Image policy independent of agency
- **WHEN** two offers from different agencies have image URLs with the same `image.generic` value
- **THEN** both cards apply the same image visibility rule without inspecting agency IDs

#### Scenario: Indistinguishable detail choices
- **WHEN** multiple offers of a tour have the same displayed distinguishing facts
- **THEN** the detail shows one choice and explains that the similar options need inquiry, while distinct offers remain separately selectable

#### Scenario: Immediate quote wording
- **WHEN** a detail presents quote support or its unavailable state
- **THEN** its Persian wording uses «استعلام آنی»

#### Scenario: Readable quote expiry
- **WHEN** a quote returns an offset-bearing expiry instant
- **THEN** the preview states its validity through a Jalali date and 24-hour time labelled Tehran, without showing raw ISO text

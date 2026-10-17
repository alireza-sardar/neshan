## MODIFIED Requirements

### Requirement: Explainable offer cards and details
Offer cards SHALL identify agency, trip kind, ordered route or meeting point, date kind, duration, transport, price kind/basis, availability, match/unknown reasons and freshness. Details SHALL preserve applicable offer choices, itinerary, hotels and services when supplied, and SHALL expose live quotation only for supported offers. Itinerary descriptions SHALL show source-preserved line breaks without flattening separate day fragments into a single sentence. Image visibility SHALL be based only on image presence and `image.generic`, regardless of agency identity. A current offer with agency-declared registration-channel evidence SHALL display a channel-kind confirmation label from generic offer data; no agency-specific UI branch or private contact identifier SHALL be required.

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

#### Scenario: Multi-line daily description
- **WHEN** a detail response provides newline-separated evidenced daily fragments
- **THEN** the detail shows those fragments on separate lines in their original order

#### Scenario: Telegram registration needs confirmation
- **WHEN** an offer states `booking.method=agency_registration_channel`, `channel=telegram` and `requires_confirmation=true`
- **THEN** the card and detail show «ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت» without claiming confirmed inventory or exposing a contact identifier

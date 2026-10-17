# narvan-tour-crawler Specification

## Purpose
Discover and archive Narvan Ecotour's public tour candidates, normalize source-owned facts into validated bundles, and publish only fresh offers with evidenced timing, booking and traveler price basis under bounded collection.
## Requirements
### Requirement: Narvan discovery and archive provenance
The Narvan crawler SHALL discover and deduplicate tour candidates from the source's domestic and international aggregate listings, WooCommerce tour category listings with bounded pagination, and the complete declared in-scope sitemap graph. It SHALL preserve listing versus sitemap provenance, report incomplete traversal, and keep historical and rejected candidates in its separate archive.

#### Scenario: Duplicated listing cards
- **WHEN** one source tour appears twice in a carousel/listing
- **THEN** discovery yields one identity with the original listing evidence retained

#### Scenario: Sitemap-only historical page
- **WHEN** a tour URL appears in a product or international sitemap but not a successfully checked primary listing
- **THEN** it remains an archive candidate and does not qualify as a current offer from sitemap membership

#### Scenario: Category-only product
- **WHEN** a product appears in a source tour category but not an aggregate listing
- **THEN** the crawler preserves the category and card evidence, inspects its own detail for timing and booking, and does not treat category membership alone as current-offer proof

#### Scenario: Category pagination or template drift
- **WHEN** an observed category has next-page links or its product-card template changes
- **THEN** discovery follows only bounded same-category pagination and reports incomplete coverage on failure rather than silently omitting candidates

#### Scenario: Legacy listing URL redirects to another candidate
- **WHEN** a listed tour URL redirects to a different in-scope tour URL already discovered
- **THEN** the first URL is retained as an archived alias, excluded from independent publication and not repeatedly fetched as a failed detail

#### Scenario: Failed listing or sitemap child
- **WHEN** a required source request fails or a published map remains unvisited
- **THEN** coverage is partial and the previous archive is preserved without certifying an empty current listing

### Requirement: Narvan source-owned normalization
The provider SHALL emit validated `NormalizedTourBundle`s through `BaseTravelCrawler` and preserve exact evidenced origin/meeting point, ordered itinerary visits, fixed dates, transport, applicable accommodation categories and price amount, currency, basis and exclusions. Absent facts SHALL remain unknown; international airfare and visa estimates SHALL not be combined with a base rate. The provider SHALL retain the calendar event dates and the same widget's authored month-name mapping, geographic icon and contextual detail-page contact action as distinct page-owned evidence. A calendar SHALL corroborate or conflict with the same tour's authored schedule; its numeric month key and rendered `passed` styling SHALL not by themselves override the month label defined by that widget. A geographic icon SHALL NOT automatically become the departure origin. The provider SHALL extract explicit outward location and ordered daily travel/visit claims from narrative with source-span provenance before reporting a field unknown. Reviewed overrides SHALL be scoped to their own evidence phrases; an unrelated prose edit SHALL NOT invalidate all route facts. Cart quantity SHALL count as per-person only when source commerce and person-capacity evidence establish that unit.

#### Scenario: Domestic overnight tour
- **WHEN** a detail page states its Tehran meeting point, dated outward/return journey, two hotel nights, bus transport and a toman price
- **THEN** the normalized bundle preserves those owned facts and converts only the known toman amount to IRR with factor ten

#### Scenario: International partial package price
- **WHEN** a tour publishes a dollar package rate plus separately estimated airfare and visa cost
- **THEN** the components and their source conditions remain separate and the offer is not presented as a complete comparable IRR price

#### Scenario: Unstated hotel identity
- **WHEN** a page promises a three-star hotel but names no property
- **THEN** the accommodation category is preserved without inventing a hotel name

#### Scenario: Visible calendar versus CSS date key
- **WHEN** a calendar event has `data-start=1405-09-24` and its own widget maps month 09 to `مهر`, which renders day 24 under `مهر 1405`
- **THEN** 24 Mehr is retained as calendar evidence, the numeric-month relabel is recorded, and month 09 is not treated as Azar

#### Scenario: Calendar corroborates a Vietnam departure
- **WHEN** a Vietnam listing states 1–11 Azar 1405 and its own calendar visibly marks those same days
- **THEN** the fixed date is retained with calendar corroboration and no departure is inferred from unrelated page calendars

#### Scenario: Map icon and itinerary ownership
- **WHEN** a cycling tour's map icon says Tehran and its reviewed program describes a loop within Tehran
- **THEN** Tehran can be retained as evidenced city-level route context while an exact meeting point remains unknown; a map icon naming Fars on another tour does not become that tour's departure origin

#### Scenario: Reviewed Vietnam itinerary and stays
- **WHEN** the Vietnam page's unchanged daily program names actual visits and named hotels or cruise in authored day/stay blocks
- **THEN** the normalized tour preserves those visits and repeated stay segments in travel order with each evidenced accommodation identity, while unspecified nights and the outbound city remain unknown

#### Scenario: Explicit first-day departure
- **WHEN** day one says departure from Tehran or Imam Khomeini Airport and a return day mentions Tehran
- **THEN** the outward location is derived from day one with its source sentence, and the return does not substitute for a missing outward origin

#### Scenario: Prose edit outside a route claim
- **WHEN** a daily paragraph changes unrelated wording while its explicit ordered places remain
- **THEN** those place facts and their phrase evidence survive without a whole-program hash match

#### Scenario: Unstated charge basis
- **WHEN** a tour states an amount but no defensible traveler unit
- **THEN** it remains indicative with an unspecified basis and is not exposed as a comparable per-person amount

### Requirement: Narvan current offer classification
A freshly listed Narvan tour with a year-qualified future departure, no sold-out/cancelled signal, a coherent source-owned base price, an evidenced route/origin and an enabled tour-owned booking action or matching agency-declared registration channel MAY be marked currently offered. Domestic product stock/meta SHALL be positive; international status SHALL be assessed from its own listing, timing, rate and registration evidence rather than family membership. A `purchasable` CSS class or generic footer contact alone SHALL NOT suffice. An unstated traveler basis SHALL remain unknown and the price SHALL be indicative and noncomparable. A current published offer SHALL not claim confirmed seats, per-person basis or final price when those are not explicitly evidenced; registration-channel offers SHALL require capacity confirmation.

#### Scenario: Sold-out future domestic tour
- **WHEN** a future card says `تکمیل ظرفیت` or its matching product is out of stock
- **THEN** that choice remains noncurrent despite its future date and price

#### Scenario: Future domestic product with enabled booking
- **WHEN** a fresh card and matching detail show a future fixed date, in-stock state, enabled same-product cart control, coherent route, price and explicit traveler charge basis
- **THEN** the offer can be published as requiring agency confirmation, with checked-at provenance

#### Scenario: Purchasable markup without a booking control
- **WHEN** a product carries `purchasable` CSS but its rendered detail has no enabled same-product cart control
- **THEN** it remains noncurrent unless another verified tour-specific enabled booking action exists

#### Scenario: Cart price without traveler basis
- **WHEN** an enabled cart labels its quantity only as `تعداد محصول` and neither the detail nor booking path establishes how many travelers the amount covers
- **THEN** its price basis remains unknown and the amount can be shown only as indicative with «مبنا اعلام نشده» if the other current-offer conditions pass; it is excluded from comparable per-person price filters and sorts

#### Scenario: Generic Telegram inquiry
- **WHEN** an international editorial tour has a future date and a generic Telegram contact action but no verified current product state
- **THEN** that contact link alone does not make the tour current

#### Scenario: Contextual inquiry without complete offer evidence
- **WHEN** the Vietnam detail has a `شروع سفر` action but lacks an explicit outbound origin and final traveler price basis
- **THEN** the action is preserved as a tour-page inquiry signal while the offer remains noncurrent with the distinct unresolved reasons

#### Scenario: Declared registration channel
- **WHEN** a fresh listed future unsold tour has its own enabled CTA to the agency-declared Telegram registration channel, positive per-tour status and a coherent base rate
- **THEN** it may be current with `agency_registration_channel`, capacity requiring confirmation, and no confirmed-inventory claim

#### Scenario: International tour assessed individually
- **WHEN** an international tour has the same relevant positive timing, listing, rate and registration evidence without a source negative
- **THEN** its family alone does not reject it

#### Scenario: Generic contact remains insufficient
- **WHEN** a page has only a footer or unrelated generic contact link without matching tour-level positive evidence
- **THEN** it remains noncurrent

### Requirement: Bounded Narvan collection
The crawler SHALL use pooled paced direct HTTP for evidenced public HTML/XML, bound requests, elapsed time, response bytes and queued detail work, persist completed units incrementally and resume after budget interruption. It SHALL report actual resource observations and unsupported live quote capability. The `normalize` command SHALL perform zero network requests, reuse archived captures regardless of extractor-version differences when their required facts remain available, and report recapture-required units without fetching them.

#### Scenario: Budget cutoff
- **WHEN** the request or time budget ends during detail collection
- **THEN** completed archive/checkpoint units remain usable and unfinished units stay pending without an exhaustive coverage claim

#### Scenario: No live quote API
- **WHEN** a caller requests a Narvan live quote
- **THEN** the provider reports unsupported rather than fabricating inventory or a final price

#### Scenario: Old archived capture
- **WHEN** offline normalization encounters an older capture with enough retained public facts
- **THEN** it normalizes from that capture with zero HTTP requests

#### Scenario: Missing capture
- **WHEN** an offline unit lacks a required source block or capture
- **THEN** the command reports a recapture requirement or failure without opening a connection

### Requirement: Narvan unified Tours adapter
The Narvan registration SHALL expose an agency-owned, source-evidenced search adapter when `NARVAN_TOURS_ENABLED=1` and SHALL remain disabled by default. The adapter SHALL preserve explicit origin and ordered stops, resolve only reviewed destination places and published country/province regions, classify day and group trips from evidenced duration/program facts, and select a comparable base price only from an evidenced per-person adult rate. Unknown geography, charge basis, hotel facts and capacity SHALL remain unknown; registration-channel offers SHALL retain their capacity-confirmation meaning.

#### Scenario: Published domestic place and exact cart basis
- **WHEN** a current Narvan product explicitly visits Kalardasht and its cart rate states a per-person basis
- **THEN** the projection resolves the reviewed Kalardasht city and exposes the per-person amount without inferring any other rate basis

#### Scenario: Telegram registration with unspecified basis
- **WHEN** an eligible Narvan product has a Telegram registration channel and a numeric rate whose traveler basis is unstated
- **THEN** the offer remains eligible with capacity confirmation, but its rate is indicative and noncomparable

#### Scenario: Explicit international country
- **WHEN** a Narvan international product explicitly names Japan in its source-owned title
- **THEN** Japan is a visited destination country and no connecting flight creates an additional stop

#### Scenario: Disabled by default
- **WHEN** `NARVAN_TOURS_ENABLED` is absent or not `1`
- **THEN** Narvan is omitted from unified Tours meta, facets and results even if older projected rows exist

#### Scenario: Bounded current-cohort refresh
- **WHEN** Narvan is enabled and the catalog has a nonempty listed cohort of at most 60 Narvan URLs
- **THEN** the scheduled refresh checks only those URLs plus two aggregate listings under request, time and pacing bounds and reports Narvan status independently

#### Scenario: Refresh seed missing or too large
- **WHEN** Narvan is enabled but its catalog URL cohort is empty or exceeds 60
- **THEN** the refresh reports Narvan failure and does not silently skip or partially renew it, while other agencies continue

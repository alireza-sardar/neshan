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
The provider SHALL emit validated `NormalizedTourBundle`s through `BaseTravelCrawler` and preserve exact evidenced origin/meeting point, ordered itinerary visits, fixed dates, transport, applicable accommodation categories and price amount, currency, basis and exclusions. Absent facts SHALL remain unknown; international airfare and visa estimates SHALL not be combined with a base rate. The provider SHALL retain the calendar event dates and the same widget's authored month-name mapping, geographic icon and contextual detail-page contact action as distinct page-owned evidence. A calendar SHALL corroborate or conflict with the same tour's authored schedule; its numeric month key and rendered `passed` styling SHALL not by themselves override the month label defined by that widget. A geographic icon SHALL NOT automatically become the departure origin.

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

### Requirement: Narvan current offer classification
Only a freshly listed domestic WooCommerce product with a year-qualified future departure, same-product in-stock state, an enabled same-product booking control, a coherent price and charge basis, and no explicit sold-out or cancellation signal SHALL be marked currently offered. A `purchasable` CSS class without a working same-product control SHALL NOT suffice. International editorial listings without equivalent verified product status or tour-specific booking SHALL remain noncurrent. A current published offer SHALL not claim confirmed seats, per-person basis or final price when these are not explicitly evidenced. A contextual tour-page contact action SHALL be recorded separately from a product cart and generic footer contact; it SHALL NOT alone prove stock, traveler price basis or exact origin.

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
- **THEN** its price basis remains unknown and it is withheld from current Tours publication pending source evidence

#### Scenario: Generic Telegram inquiry
- **WHEN** an international editorial tour has a future date and a generic Telegram contact action but no verified current product state
- **THEN** that contact link alone does not make the tour current

#### Scenario: Contextual inquiry without complete offer evidence
- **WHEN** the Vietnam detail has a `شروع سفر` action but lacks an explicit outbound origin and final traveler price basis
- **THEN** the action is preserved as a tour-page inquiry signal while the offer remains noncurrent with the distinct unresolved reasons

### Requirement: Bounded Narvan collection
The crawler SHALL use pooled paced direct HTTP for evidenced public HTML/XML, bound requests, elapsed time, response bytes and queued detail work, persist completed units incrementally and resume after budget interruption. It SHALL report actual resource observations and unsupported live quote capability.

#### Scenario: Budget cutoff
- **WHEN** the request or time budget ends during detail collection
- **THEN** completed archive/checkpoint units remain usable and unfinished units stay pending without an exhaustive coverage claim

#### Scenario: No live quote API
- **WHEN** a caller requests a Narvan live quote
- **THEN** the provider reports unsupported rather than fabricating inventory or a final price

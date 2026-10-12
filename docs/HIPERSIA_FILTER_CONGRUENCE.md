# Hipersia / Tahagasht Tours congruence audit

Audited 2026-10-12. Mapping defects are repaired in `hipersia-public-v4`, but full
filter congruence is **not established**. Hipersia was subsequently retired from
the active agency registry and remains disabled in the app; this audit is retained
as historical evidence.
Missing source facts and unresolved associations are unknown, not invented defaults.

## Evidence and scope

The input is the private diagnostic archive
`var/hipersia-relationships/completed-replay.sqlite3`, containing 30 immutable
captures and twelve successful tour details from 2026-10-11. A copy was imported
offline into `var/hipersia-filter-congruence/final/catalog.sqlite3` and
exported as `normalized.jsonl`; customer archives/catalogs were not used or changed.
No full crawl or listing refresh ran. Source publication remains distinct from
qualified current availability regardless of whether the saved listing timestamps
are within the 24-hour freshness window.

Actual code inspected: `BrowseFilters`, `_load`, `_matches`, `current_bundle`,
`published_prices`, `future_dates`; `TourFilters`; shared offer matching and catalog
round trips; `telegram_web/index.html` and `assets/tours.js`. Native UI has twelve
filter inputs and six sort options. Listing scope and include-expired/excluded are
legacy request parameters, not rendered controls. Stars offers 3+, 4+, 5; other
location/night/meal/transport facets are dynamically sourced from current metadata.

Known-profile Playwright/CDP observation used loopback port 9339 and `BrowserLane`:
two public detail pages, Brazil `90907` and China `109102`, and a temporary local
app with an isolated test identity and diagnostic catalog. The actual local API
had zero current cards; separate historical public-data response fixtures verified
the detail renderer's ability to display saved facts. These fixtures do **not**
establish public eligibility. Both programs rendered; China's MERCURE WANSHANG and
SAN WANT displayed four stars and four nights each. No live quote was requested.
The app filter screenshot confirmed the Persian labels, Gregorian exact date,
IRR labelled toman, six sorts and no archive controls. Operator tabs survived.

Private CDP evidence/screenshots: `var/hipersia-filter-congruence/final/cdp.json`,
`ui-filters.png`, `ui-detail-90907.png`, `ui-detail-109102.png`. Only source document
GET/200 responses were observed on these two pages; no XHR/fetch tour API was seen
in this bounded navigation. Headers, cookies and browser identifiers were excluded.
The first diagnostic run failed rendering because its fixture lookup did not decode
an encoded tour ID; corrected run-2 completed and the final run verified updated
publication metadata. Six source document visits occurred across three attempts,
paced at least 0.8 seconds. Independent DOM titles, price rows and China's hotel
names matched the persisted normalized sample. This is not a site-wide audit.

## Congruence matrix

All rows describe semantic support **below** the unchanged current-only and agency
gates. A field can be normalized correctly yet lack the offer association required
by a filter. “Unknown” rejects an active exact constraint, while an omitted
constraint can retain the offer for internal inspection.

| Designation | Tahagasht source → normalized field / meaning | Hipersia normalized field / sample evidence | Status after fixes |
| --- | --- | --- | --- |
| Agency | Tahagasht registry identity → `agency_id`; app literal and loader select Tahagasht only | `agency.id=hipersia` / all twelve bundles | Intentionally gated; not enabled |
| Query | Published title, summary, description, locations and hotel names → `search_text`, all normalized query tokens required | Same common text fields; `90907` “تور برزیل”, `109102` and named hotels | Congruent text vocabulary through `text_key` |
| Origin | Source city/airport metadata and observed bilingual config → `product.origin_options` names/codes/aliases | `90907` supplies “فرودگاه امام خمینی”; no source code or تهران city alias. Owned synthetic alternatives keep تهران/تبریز separately on variants/offers | Names congruent; codes/aliases missing in source sample. Product-only app matching is ambiguous for different owned alternatives |
| Destination / route | Explicit ordered nights/city clauses → `destination_stops`; exact name/code/alias equality, no connection inference | `90907`: سائوپائولو → مانائوس → ایگواسو → ریودوژانیرو; `109102`: پکن → شانگهای; `92388` preserves repeated Tehran at end; flexible `119012` keeps unknown chosen route | Congruent evidenced order/names; unsupported aliases remain missing |
| Nights | Stated nights → product/variant duration, or complete same-offer stay sum; never days minus one | `109102` 8 nights / 9 days; `93530` 7 / 8; `90907` 12 days and unknown nights. Owned group variants retain duration; partial multi-group duration is not globalized | Congruent where stated; missing source elsewhere |
| Exact start date | Year-qualified source calendar → `departures.start.iso_date` plus offer `departure_scope=specified` and IDs | `90907` 1401/11/20 → 2023-02-09, historical; six on-request products and two with no dates. Fixed owned synthetic group dates now select only their offers | Missing scope mapping fixed; real table/date associations remain ambiguous, and no future fixed departure is evidenced in the sample |
| Hotel name | Source hotel name → `hotels.name`, `text_key` substring match through offer accommodation | `109102`: MERCURE WANSHANG / SAN WANT; `93530`: Holiday Inn Moscow / River Palace Hotel. Four hotels in two combinations, no demonstrated associated rates | Name matching congruent; real hotel-rate association unknown, so active hotel filters cannot select those unbound offers |
| Stars | Source rating → `hotel.star_rating` 0–5; every stay in matching offer must meet minimum | Four source hotels are 4 stars; no default rating for generic unnamed accommodation | Scale congruent; same association limitation as hotel name |
| Meal plan | Source member `roomService(s)` → stay code; all offer stays must match BB/HB/FB/AI/UAI/UI/RO | Explicit member codes/Persian labels now canonicalized; unknown labels retain description/raw provenance. Real four named hotel stays have no member-specific meal labels | Mapping fixed for explicit labels; source/member scope missing in real sample. Global breakfast is not copied |
| Transport | Published flight segments → `TransportSegment.mode`, offer `transport_option_id` | Explicit primary flight text retained on four products; generic local “tourist vehicle” stays unknown. Owned synthetic train/bus groups now bind their own choices | Enum/ownership mapping fixed; real table/transport association remains unknown |
| Currency | Source components → decimal `amount_decimal` and ISO currency; IRR displays as toman | `90907` row 435000000 IRR + 2840 USD, separately; `111689` 45 USD; synthetic 1,234.50 toman → `12345.00` IRR, factor 10; EUR supported but not evidenced in these rates | Congruent units/decimals; grouped fractional parsing fixed. Currency filter also requires comparable adult double-room basis |
| Price min/max | Complete known single-currency adult per-person double-room components, same offer; IRR bounds interpreted in toman | Real detail rows retain header-owned `per_person`, but traveler `unspecified` and occupancy null. Category basis unknown. Mixed components stay separate | Missing traveler/room context in source; all twelve bundles have zero comparable prices. Numeric bounds cannot safely match |
| Title / newest sort | Normalized title / collection `observed_at`, not departure or listing age | Same fields retained for all twelve | Congruent mechanisms; newest describes capture time, not newly available inventory |
| Departure sort | Earliest non-expired specified offer departure; unknown last | Scoped fixed applicability repaired; real historical/on-request/unbound schedules supply no sortable current exact dates | Mapping repaired; unsupported for real sample |
| Price sorts | Single comparable currency amounts first, unknown/mixed last; no FX | All sample adult double-room totals unknown; published component detail still inspectable | Unsupported comparable prices; no fabricated ordering by partial advertised amounts |
| Stars sort | Maximum stars in selected offer's hotels, with unbound hotel display fallback if no hotel constraints | Four known ratings available for display, no bound hotel offers; no rating invented for remaining products | Shared sort semantics retained; does not certify a hotel-bound rate |
| Listing / freshness | Positive classified current membership + URLs + aware check age 0–86400s, not sold out/expired | `currently_offered=None`, `listing_checked_at=None`, `current_listing_urls=[]`; native publication time/URLs separately retained under `extra_attributes.publication_listing` | Publication/current field separation fixed; qualifying evidence missing: 0/12 eligible |
| Legacy scope / expiry / exclusion | App forces current-only, ignores archive-opening flags; internal catalog can explicitly inspect history | Historical facts remain in catalog; listed/unlisted are publication states, not inventory | Congruent public rejection; legacy flags cannot rescue Hipersia records |

## Evidence pointers

Tahagasht source mappings: `travel_crawlers/agencies/tahagasht/normalize.py:81`
(locations), `:115` (traveler rules), `:245` (duration), `:394` (member meal),
`:462` (offer associations). Common contracts and exact matching:
`travel_crawlers/domain.py:68` (locations), `:295` (transport enum), `:666`
(filters); `travel_crawlers/normalization.py:15` (text) and `:25` (explicit
duration); `travel_crawlers/miniapp.py:34` (exact locations), `:41` (browse
filters), `:59` (current gate), `:117` (price basis), `:150` (departure sorting
facts), `:187` (agency loader), `:225` (filter/sort execution);
`travel_crawlers/service.py:164` (same-offer matching), `:199` (internal saved
search); `travel_crawlers/catalog.py:184` (validated stored bundle retrieval).

Hipersia implementation: `travel_crawlers/agencies/hipersia/normalize.py:23`
(meals), `:32` (transport enum), `:46` (dates), `:122` (money), `:212` (partial
durations), `:230` (current/publication separation), `:278` (owned variants),
`:321` (hotels/stays), `:373` (transport), `:396` (offers).
The current availability assignment stays unknown; owned variants,
departures, stay meals and transport are mapped before the `offer` helper attaches
references. Source groups and selectors remain in field evidence and exports.
Precise updated line anchors are recorded in the change's `verification.md`.

Rendered designations: `telegram_web/index.html:58`–`:84`, and
`telegram_web/assets/tours.js:3` (enum labels), `:8` (input map), `:98` (facet
options), `:233` (route/details), `:249` (hotels), `:286` (rates). No frontend
regions were edited for this order. Exact filter matching does not use the
internal catalog's broader substring location search.

Regression evidence: `tests/test_hipersia_filters.py` uses four real sanitized
source templates through persisted archive/catalog imports, and controlled
relationship variants based on `relationships-synthetic.html`. It tests match,
no-match and unknown for exact locations, durations/dates, scoped alternatives,
hotel names/stars/meals/transport, currencies/bounds, freshness and all sort
selections. Synthetic group templates establish regression behavior, not the
existence of those combinations or future dates on hipersia.com. The app gate is
overridden only inside explicitly labelled isolated diagnostic tests, never in
production or saved bundles.

## Detail sections

Published itinerary, ordered route, original description, stated days/nights,
named hotel/stay facts, scoped rate components, original schedules, services and
policies can be rendered from the common domain. Date precision and estimates
remain cautious. Brazil's rates stay unlabeled per-person alternatives; hotel
or room context is absent. China shows named hotels and nights without attaching
an invented price. Generic unnamed hotel descriptions remain raw source facts.
Historical fixed departures must remain outside current public detail access.
Exact date-and-party live quotation is explicitly unsupported by the Hipersia
provider and must have an informative unsupported UI state.

## Remaining enablement checklist (requires a separate approved change)

1. **Source and freshness:** observe qualifying current main-list evidence through
   the same CDP strategy; implement/version an Hipersia-specific positive classifier
   and completed freshness audit. Specify qualifying evidence and expired/sold-out
   overrides in `hipersia-archive` and `tour-current-availability`. Reachability,
   old fixed dates and “با شما” alone cannot substitute for qualified booking data.
2. **Consumer code:** extend `BrowseFilters.agency_id`, `MiniAppTours._load`'s
   Tahagasht-only SQL and metadata, and agency scoping in search/detail/quote routes.
   Add an agency selector/agency-labelled result and source text in HTML/JS.
   `telegram_app.py` currently hardcodes Tahagasht in quote request construction;
   route by agency and preserve explicit Hipersia unsupported quotes.
3. **Coherence and unknowns:** use each offer's owned origin before product fallback
   when alternatives have different rate/duration/transport groups. Reproduction:
   synthetic product `123`, origin تهران + bus + 9 nights returns its تبریز-owned
   rate under the existing product-level origin filter. Mapping now preserves the
   correct offer origin but the consumer does not check it. Add an agency-safe fix
   with Tahagasht preservation regressions. Scope facets to meaningful evidenced
   filterable facts and communicate unsupported meal, price basis or hotel-rate
   context; hide unknown mode codes. Do not synthesize source labels to fill filters.
4. **Missing source rates:** observe adult/room basis, unambiguous accommodation,
   transport and departure associations where the source supplies them, then map
   and verify them. If the source still omits them, retain unknowns and explicit
   unavailable filter support; enabling a selector cannot achieve full congruence.
5. **Specs/tests:** update `telegram-tour-browser` for agency selection/scoping and
   informative unsupported functionality; revise agency availability contracts;
   retain pricing/normalization/catalog contracts. Test authenticated endpoints,
   same-offer aliases/origin alternatives, freshness, privacy, unsupported quotes,
   facets and real mobile/desktop CDP behavior; run baseline and strict validation,
   then archive normally.
6. **Deployment, only after owner authorization:** offline versioned reimport into
   a staged catalog preserving immutable history; bounded paced qualifying refresh
   into the correct isolated provider archive; deploy reviewed server/static assets
   and refresh scheduling using the existing operations workflow. Verify current
   gate age, agency isolation and no fabricated prices/inventory, with rollback
   artifacts and an authorized restart only if the deployment requires it.

This order performs none of those enablement/deployment steps. No push, commit,
service restart or changes to worker_1's live quote rendering were made.

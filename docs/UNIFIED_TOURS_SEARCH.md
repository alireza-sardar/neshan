# Unified Tours backend v2

The backend searches saved offers from all **Tours-enabled registered agencies** together. Tahagasht and Dalahoo are enabled by default; Arand is enabled by `ARAND_TOURS_ENABLED=1` in the production app and refresh service, or `ARAND_TOURS_PREVIEW=1` in an isolated preview. Narvan is disabled by default and joins only with `NARVAN_TOURS_ENABLED=1` after source-qualified bundles are imported and the matching projection is rebuilt. Hipersia is excluded. Agency is a filter. These endpoints do not crawl, consume Maps quota, select inventory or calculate a payable quote. Existing v1 and `/api/tours/{id}/quote` are unchanged. Rollout is opt-in; frontend integration consumes the feature flag described below.

## Prepare the catalog

```bash
.venv/bin/python scripts/rebuild_tour_search.py --catalog var/travel-catalog/catalog.sqlite3
```

The additive backfill reads one validated bundle at a time. Each agency commits independently; a failure preserves its preceding projection, produces a typed warning and exits nonzero. No source archive or immutable bundle version changes. A failed agency whose preceding projection is incompatible is suppressed until its successful rebuild; healthy agencies remain queryable. Compatible preceding rows can remain visible only while their evidence is fresh, with a failure warning. Subsequent `TourCatalog.save_bundle` writes refresh just that product in the same transaction as its normalized entities. Increment `search_projection.VERSION` and repeat the backfill when changing projection or place-resolution rules. An absent/incompatible projection returns `projection_rebuild_needed` 503 with `rebuild_needed:true`; v1 still works. This order does not authorize deployment or service restart.

When a deployed reader and the repository writer expect different projection versions, stage a SQLite online backup of the catalog in a private deployment directory and run the command above with `--catalog` pointing to that copy. Verify `PRAGMA integrity_check`, the stored `search_projection_version`, agency states and representative v2 queries against the staged copy. Quiesce catalog writers and the refresh timer before swapping the verified file; then use the guarded `scripts/deploy_telegram_tours.py` restart. Restarting the new reader against an old projection produces 503 until the matching rebuild is installed. A ranking-only cursor version bump does not require another projection rebuild.

The lightweight registry is the Tours agency directory. An agency-owned adapter declares reviewed Persian `name_fa`, `tours_enabled`, `search_adapter` and optional display order. Enabled entries drive refresh, accepted `agency_ids`, meta, facets, warnings and benchmark coverage; no v2 slug/name list is edited for onboarding. Unknown or disabled agency filters return HTTP 422. An enabled registration with no projected rows appears in meta with zero counts and `unavailable`; indexed but currently empty agencies report `empty` or `stale` as applicable. Disabling a registration hides its rows from v2 without deleting them. Enabling a newly registered agency requires a successful offline projection rebuild to populate its historical catalog bundles; the existing two agencies do not need a rebuild for this registry refactor because stored facts remain `offer-search-4`.

The Persian-label and equivalent province/city option rule is applied by the v2 reader to existing indexed destination IDs. It changes no stored offer facts or place resolution, so it does not change the projection version or require its own rebuild. A catalog already on an older projection version still needs the version-matching rebuild described above before v2 can serve it.

## Routes

All routes require the existing Telegram session. POST routes require `X-CSRF-Token`.

| Route | Meaning |
|---|---|
| `GET /api/tours/v2/meta` | Agency names, evidence capabilities, current offer counts, current tour counts, source freshness and aggregate facets |
| `GET /api/tours/v2/places?q=تهران&limit=10` | Canonical name/English/alias autocomplete; only represented current places by default |
| `GET /api/tours/v2/places?q=Tabriz&include_empty=1` | Also include reviewed places with no current offers |
| `POST /api/tours/v2/search` | Filter individual current offers, then rank and page compact travel-family cards |
| `POST /api/tours/v2/{tour_id}` | Published detail and current related choices, optionally preselected by `offer_id` and `option_date` |

Meta `current_count` counts display families, `current_offer_count` counts indexed offers, and `current_tour_count` counts distinct products. Facet counts are distinct families with at least one same-offer match, never hotel rows or traveler-rate lines. Source freshness is not inventory confirmation. A failure or stale agency is identified in `warnings`; it does not hide healthy agencies.

V2 meta/search/detail consistently expose Persian agency `name_fa` labels; bilingual source bundle names stay intact in storage.

### Search request

```json
{
  "agency_ids": [],
  "query": null,
  "origin_city_id": "place:thr",
  "destination_ids": [],
  "date_from": "2026-10-15",
  "date_to": "2026-11-01",
  "include_on_request_dates": true,
  "duration_buckets": [],
  "nights_min": null,
  "nights_max": null,
  "trip_kinds": [],
  "transport_modes": [],
  "meal_plans": [],
  "stars_min": null,
  "price_min_irr": null,
  "price_max_irr": "50000000",
  "availability": [],
  "match_mode": "relaxed",
  "sort": "best",
  "cursor": null,
  "limit": 20
}
```

An empty agency list means all Tours-enabled registered agencies. IDs come from meta/places, not guessed strings. Origin matching is exact against the offer's own evidenced city. An offer without owned origin uses evidenced product alternatives; selected alternatives are labelled `product_fallback`, and alternative origins never become sequential trip stops. Unknown meeting-point cities do not default to Tehran.

Within multi-select filters the values are OR alternatives. Different filter groups are AND constraints on the same offer. Destination matches an evidenced ordered stop, its resolved ancestors, or an explicitly published visited region. Visited regions are separate route facts and do not change the parents of transit stops. A partially unresolved route cannot prove a contradiction merely because the selected city is absent from its resolved subset, but it also cannot positively match that city without evidence. A route whose country facts are all known can contradict a country constraint.

A known contradiction always excludes. A selected destination requires a positive evidenced place match in both modes; an unresolved/unknown destination is excluded, including from totals and contextual facets. Other unknown active facts include with `match.unknown` in relaxed mode and exclude in strict mode. Explicit `unknown` availability or duration buckets can be requested directly. With a date range, on-request dates only appear when the toggle is enabled; they remain unknown dates, so strict date matching excludes them. No year or return date is fabricated.

Sort values: `best`, `price_asc`, `price_desc`, `departure`, `duration`. Best ordering starts with the count of **matched active predicates**. An active date range then breaks equal-score ties in favor of an evidenced in-range fixed/window date over on-request/unknown dates. Only an active IRR price bound adds a comparable **exact** base-price preference. Without a price bound, price kind has no effect on `best`. Score is `matched / active` (1 with no predicates); matching groups are `query`, `origin_city`, `destination`, `date`, `duration`, `nights`, `trip_kind`, `transport`, `meal_plan`, `stars`, `price`, `availability`.

Within each equal-relevance tier, `best` interleaves agencies by a deterministic square-root proportional schedule. For agency count `n`, tier minimum count `n_min`, and that agency's 1-based row position `k`, its ascending fairness key is `(k - 0.5) / min(3, sqrt(n / n_min))`. Ties use registry display order, agency ID and result ID. The 3:1 weight cap prevents an enormous agency from occupying every early slot; the square root lets a larger agency receive more slots without simply flooding by raw count. Each agency locally promotes the first matching card of each normalized short title before additional same-title cards, then sorts by freshness and nearer future fixed/window departure without a date filter, or by nearer departure and freshness with a date filter. This is presentation diversity: same-title Dalahoo executions can have different programs, so they remain separate offers. Every explicit sort first orders by the number of unknown active filters (zero means fully matched), then applies its selected key within that tier. Price sorts still put unknown/noncomparable prices last within a tier and compare decimal strings exactly. Departure sorts use the earliest remaining eligible owned schedule. Duration sorts use evidenced nights then days with unknowns last. Explicit sorts do not use the fairness schedule. The ranking cursor version changes when this order changes, while the stored projection version changes only with indexed facts or schema.

### Search response

`results[]` contains one representative same-offer match per `agency.id + card_id` (the compatibility field remains `family_id`), with `result_id`/`offer_id`, `tour_id`, agency, title, image or null, trip kind, route, date, duration, transport modes, hotel or null, meal plan or null, price, availability, match, freshness, capabilities and source URL. A provider can publish a source-owned `card_family_id`, neutral title and supported choice axes for reviewed dynamic packages; otherwise the normalized product id is the card and its offers become option axes. `option_summary` reports matched-offer count, date count/range, hotel count/star range, product count, durations and comparable price range under the active filters. The representative is only the card preview: its hotel, date and price remain one owned offer and are never combined from different rows. For `best` results it also adds `same_title_count` and 1-based `same_title_position`, counting matching cards of that agency and relevance tier with the same normalized short title. Decimal amounts are strings; dates are ISO with Jalali `{y,m,d,month_name}` parts. Every result has `date.kind`: `fixed`, `window`, `on_request` or `unknown`. An unknown kind has no invented date. Image objects carry `generic:true` for reviewed default flight graphics and airline logos; `generic:false` is not an assertion that the photo is unique. No formatted HTML, source payload, cookie or archive path is returned.

Additional fidelity fields:

- `dates[]`: every current schedule owned by this offer; `date` is its earliest representative.
- `route.order_known`: unordered source fallback sets stay explicitly unordered.
- `route.origin_alternatives`: fallback alternatives; no combined origin trip.
- `hotels[]` and `meal_plans[]`: complete associated combinations. A multi-hotel offer's singular `hotel` stays null rather than naming only its first hotel. Stars filtering uses the minimum of all associated known hotel ratings; a missing rating remains unknown. Meal matching uses the associated source stay codes.
- `price.completeness`, `requires_confirmation`, `additional_costs`, `components`: base rates stay distinct from unknown/extra costs and mixed currencies. An advertised base of zero does not make a tour with an unpriced mandatory ticket free.
- `date.end_derivation`: supplied return estimates retain their provenance.

The unified card and detail render a genuinely mixed-currency `components[]` base as ordered, isolated amounts when `original` is null. Known mandatory `additional_costs[]` appear on a separate «هزینهٔ جدا» line, never inside the base sum. For Arand's Kenya execution 9203, ECO's base is **۱٬۲۹۵ دلار** for a double room, the 5-star group's base is **۱٬۵۵۰ دلار**, the approximate **۲۰۵٬۰۰۰٬۰۰۰ تومان airfare** is a separate cost, and the **۴۵ دلار visa** is another cost. Those are two distinct offers with different hotels and rate tables; the airfare is not an IRR package component. Incomplete or malformed amounts render as inquiry; the UI does not convert currencies or imply a payable total.

`total` and `agency_counts` are fully filtered card counts. Every filter group is evaluated against one indexed offer before matching offers are collapsed to a card, so a date from one choice can never satisfy a hotel, star, meal or price constraint from another choice. Each facet is recomputed under the **other** active filters, omitting its own filter group, and counts matching cards. Useful reviewed canonical places and fixed trip, duration, transport, availability and whole-star options remain present with count zero even if no current offer uses them. Free-text meal plans and noninteger stars retain observed indexed source choices; there is no invented complete meal registry. `/places` still returns only current places by default and accepts `include_empty=1` for empty gazetteer entries. A place whose `name_fa` lacks a reviewed Persian-script label or contains Latin fallback text is omitted from `/places` and place facets; its ID and exact aliases remain valid for direct filters. For a province and city in the same country with the same normalized Persian or English name, compare their **unfiltered, currently eligible destination offer ID sets**. If the sets are identical, including two empty sets, publish only the city in `/places` and destination facets; different sets keep both reviewed choices. This rule avoids context-dependent duplicate choices while preserving distinct province searches. The `availability` facet always has `available`, `limited`, `sold_out`, `unknown`; sold-out offers remain ineligible, so that option has count zero. `applied` normalizes aliases/text, decimal strings and set ordering. `catalog_version` binds revision, eligibility transitions, refresh-status metadata and the reader ranking algorithm. `next_cursor` is opaque and request/version-bound: unchanged requests page stable deterministic ordering; changed filters return 400; a changed version or old-ranking cursor returns 409 with `code=catalog_changed`, prompting a fresh search. Maximum search page size is 50. Projection `offer-search-12` requires an explicit rebuild.

The options response may include a `party_pricing` block for its selected date and accommodation. Its bounded normalized lines retain source traveler labels, age/bed/occupancy rules and known IRR/USD/EUR components. The client requires an adult, respects coherent published capacity, sums decimal amounts locally per currency, and shows a source-owned breakdown. A `fixed_count` constraint disables editing and explains the published party size; the client never extrapolates that price.

### Progressive options

`POST /api/tours/v2/{tour_id}/options` accepts inherited search filters plus `offer_id`, `direction` (`date_first` or `hotel_first`), optional ISO `option_date`, `accommodation_key`, hotel query, option sort, option cursor and a maximum limit of 20. It returns the card identity, contextual Jalali date values with counts/minimum comparable prices, star/meal facets, one lazy page of compatible accommodation/room/board/rate rows, an exact selected offer when requested, a version-bound cursor and the serialized payload size. Every returned price, transport and availability fact belongs to one offer satisfying the active relationship constraints. Original currency components remain separate.

### Detail

Body: search filters plus optional `offer_id` and ISO `option_date`. A preselected offer must be current and belong to this tour/requested origin. Detail includes the existing product/variants/departures/hotels/stays/transport/source-link facts, all current offers in v2 shape, `preselected_offer_id`, itinerary days, services and capabilities. For a multi-product family it also returns `family_id`, the sorted `option_dates`, selected `option_date`, and bounded `family_options` compatible with that exact date. Each family option retains its own `tour_id`, `offer_id`, hotel and price; choosing a different product fetches that product's full detail. `family_option_total` and `family_options_truncated` make the bound explicit. Source-backed option text is `offers[].offer_label` when present. The original normalized offer facts remain in `published_offers`; clients must not confuse them with v2 `offers`. For selected-offer accommodation and room rates, find the matching `published_offers[].id`, follow its `accommodation_option_id` to `accommodation_options[].stay_items`, resolve those `hotel_id`s in `hotels[]`, and read only that offer's `price_lines`. The top-level `hotels[]` is the union for the current product and must not be shown as one selected option's hotels. Non-origin filters identify `matching_offer_ids` while other current choices remain selectable within the requested origin. An inactive tour returns 404. Unsupported or stale live inventory is not invented.

Each detail offer includes `matches_filters`. Its matched/unknown facts and score are evaluated against the actual request even when it remains as an alternative outside the other active filters.

Tahagasht may repeat the same dated-search card in several category listings. When those cards share one source item key and equivalent route, date, price, hotel, transport, availability and quote controls, detail exposes one choice with `offer_ids` containing every underlying ID. `offer_id` and `preselected_offer_id` name its representative; a requested duplicate ID maps to that representative. Distinct facts remain separate. `published_offers` retains the separate stored records for audit. Search retains underlying offer rows in the projection but counts and returns families; detail consolidation remains the UI choice contract.

## Normalization and evidence

Agency-specific interpretation stays in each provider's `search_facts.py`; shared date/duration/price semantics live in `search_projection.py`. Legacy bundle models retain their meanings. Providers expose `CrawlerCapabilities.search_filters`.

- **Origins:** explicit source city/code/alias or reviewed exact full-address mapping only. Dalahoo trip 33426 prefixes its address with تهران:, while 33453 and 33581 explicitly depart from Tehran in their owned day programs. Other reviewed Tehran city-walk addresses have their own evidence in `agencies/dalahoo/geography.json`. A shortened/different address never inherits a mapping. Verbatim meeting points remain separate; airport or metro references alone do not imply the city.
- **Places:** `core/search_places.json` contains reviewed exact Persian aliases and provenance. All 31 Iranian provinces use the retained Natural Earth Persian labels; existing ids are preserved. Curated Dalahoo sites require reviewed execution ids and explicit source province context. For example, مصر on the reviewed Isfahan desert itinerary resolves to its attraction identity; it does not resolve globally to Egypt or to an unspecified village. `route.stops[].resolution_status` is `resolved`, `ambiguous` or `unresolved`; unproved names retain their text and order. Fuzzy matching is disabled. `resolution_evidence` identifies the source dataset or dated public capture. `route.visited_regions` carries explicit source geography and its evidence separately: فیروزکوه retains Tehran province on a Mazandaran itinerary. Karaj's obsolete Natural Earth Tehran-parent field is not adopted.
- **Duration:** explicit counts only, never days-minus-one. Explicit one/half-day zero-night Dalahoo executions occupy one calendar-day bucket while retaining the original label. Buckets are `day_trip`, `1-3_nights`, `4-7_nights`, `8+_nights`, `flexible`, `unknown`.
- **Dates:** `user_selected` becomes `on_request`; fixed/window dates preserve explicit ISO values and `jdatetime` conversion. An unscoped offer inherits a product schedule only when every product departure is flexibly `user_selected`/`on_request`. Otherwise its kind is explicitly `unknown` and absent start/end remain null. Offset-bearing published start times can expire a departure before the next day; these are not new live flight observations.
- **Prices:** adult double-sharing base when expressly available, otherwise an unambiguous unqualified adult/person base. No per-room/child/foreign amount becomes an IRR adult rate. Different unexplained base lines stay ambiguous; no cheapest-line guessing. Mixed compulsory currencies remain separate. Partial base rates retain their kind and extra costs; they are not payable totals.
- **Trip kind:** explicit one-day zero-night -> day trip; Tahagasht evidenced flight+hotel or verified online flight+hotel configuration -> package; Dalahoo reviewed supervised multi-day fixed execution -> group tour; insufficient evidence -> other. Narrative included flight/bus services establish modes without constructing segments or hotel associations. Alternative/optional wording is excluded from those rules.
- **Availability:** observed available/limited/sold-out or unknown; checked time comes from the source observation, never index time. Tahagasht inventory remains unknown until an actual quote.
- **Capabilities:** partial/unsupported evidence levels do not override known offer facts. Dalahoo has no live quote. Tahagasht per-offer live quote requires an evidenced implemented configuration and an available quote backend.

Fresh positive listing evidence expires at 24 hours. Sold-out, excluded, invalid/past validity bounds and all-past schedules remain hidden. Changing eligibility invalidates cursors/facets even without a database write.

## Resource and verification commands

```bash
.venv/bin/python -m unittest tests.test_unified_tours_v2 tests.test_telegram_tours tests.test_travel_catalog -v
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/benchmark_tour_search.py --samples 120 --output var/tour-search-v2-benchmark.json
```

The benchmark uses a local in-process aiohttp server, disposable fixture-auth state and the real saved catalog. It reports HTTP p50/p95, cold observations, process CPU/RSS and coverage; it does not use production identities or browse/crawl. Bounds: one active SQLite worker per service, at most 16 admitted requests, eight-second SQL interruption budget for large relationship matrices, max 50 result payloads, at most 32 cache entries and 4 MiB serialized cache content, SQLite cache 4 MiB. Python object overhead and process baseline are additional; the reported RSS is measured, not a hard process cap. Cancellation waits for the admitted worker to exit. Idle retention is bounded, not zero.

Dated coverage, source captures, sanitized response example, resource results and limitations live in the change verification archive. Missing geo/date/hotel/inventory facts are explicit data gaps, not a claim of exhaustive location resolution or confirmed availability. No frontend, deployment or service restart is included.

Delivered evidence: [verification](../openspec/changes/archive/2026-10-12-unified-offer-search-v2/verification.md), [benchmark and example response](../openspec/changes/archive/2026-10-12-unified-offer-search-v2/benchmark.json), [scoped source captures](../openspec/changes/archive/2026-10-12-unified-offer-search-v2/source-evidence.json).

Final metadata correction and latest measurements/example: [follow-up verification](../openspec/changes/archive/2026-10-12-align-v2-agency-display-names/verification.md), [latest benchmark](../openspec/changes/archive/2026-10-12-align-v2-agency-display-names/benchmark.json).


## Frontend contract examples (2026-10-12)

These are excerpts from actual safe service responses against the saved catalog, not invented tour facts. Full response excerpts and their capture time are in [contract-examples.json](../openspec/changes/archive/2026-10-12-improve-dalahoo-geography-and-v2-contract/contract-examples.json). Counts expire with source freshness.

### Places envelope

`GET /api/tours/v2/places?q=آمل` returns an **object**, not a bare array:

```json
{
  "items": [
    {
      "id": "place:city:ir:4328b9fa547d",
      "kind": "city",
      "name_fa": "آمل",
      "parent_name_fa": "مازندران",
      "count": 4
    }
  ],
  "catalog_version": "1b8ab7abd2c17c5b5af90178"
}
```

`items[]` has `id`, `kind`, `name_fa`, nullable `parent_name_fa`, and distinct-current-offer `count`. For foreign cities and regions, `parent_name_fa` is the reviewed Persian country name from `country_code` (استانبول → ترکیه), or null when no Persian country mapping exists; English region labels are not used. Iranian places retain their reviewed province parents. Kinds are country/province/city/attraction. `limit` defaults 10, accepts 1–50; `q` is at most 200 characters. `include_empty` accepts only `0`/`1`. Origin controls must select a `city` item; destination controls can select any kind. Matching fa/en/aliases is autocomplete substring matching; offer filters still use canonical exact ids.

### Facet options

Actual unfiltered availability facet:

```json
[
  {
    "id": "available",
    "count": 90
  },
  {
    "id": "limited",
    "count": 23
  },
  {
    "id": "sold_out",
    "count": 0
  },
  {
    "id": "unknown",
    "count": 852
  }
]
```

With `agency_ids:["dalahoo"], availability:["limited"], match_mode:"strict"`, the origin facet still includes these global current choices:

```json
[
  {
    "id": "place:ifn",
    "count": 0,
    "kind": "city",
    "name_fa": "اصفهان"
  },
  {
    "id": "place:mhd",
    "count": 0,
    "kind": "city",
    "name_fa": "مشهد"
  }
]
```

Each option uses `id` and `count`; location options also use `kind`/`name_fa`. Facet keys: `origin_cities`, `destinations`, `trip_kinds`, `duration_buckets`, `transport_modes`, `meal_plans`, `stars`, `availability`, plus `price_range_irr` and `date_range`. Availability requests use the option `id` strings, not display translations.

### Multiple offer detail

`POST /api/tours/v2/dalahoo:33426` with `{}` yields two current boarding choices. Excerpt:

```json
{
  "agency": {
    "id": "dalahoo",
    "name_fa": "دالاهو"
  },
  "preselected_offer_id": "dalahoo:33426:offer",
  "offers": [
    {
      "offer_id": "dalahoo:33426:offer",
      "route": {
        "origin": {
          "city": {
            "id": "place:thr",
            "name_fa": "تهران"
          },
          "meeting_point": "میدان آرژانتین، بالاتر از فروشگاه شهروند"
        }
      },
      "date": {
        "kind": "fixed",
        "start": "2026-10-15",
        "end": "2026-10-15",
        "start_jalali": {
          "y": 1405,
          "m": 7,
          "d": 23,
          "month_name": "مهر"
        },
        "start_datetime": "2026-10-15T05:00:00+03:30"
      },
      "price": {
        "kind": "exact",
        "per_person_irr": "27000000",
        "basis": "قیمت هر نفر"
      },
      "availability": {
        "status": "limited",
        "checked_at": "2026-10-12T11:10:21.761277+00:00"
      },
      "capabilities": {
        "live_quote": false
      },
      "quote_inputs": {
        "supported": false,
        "origins": [],
        "reason": "agency_unsupported"
      }
    },
    {
      "offer_id": "dalahoo:33426:offer:boarding:1",
      "route": {
        "origin": {
          "city": {
            "id": "place:karaj",
            "name_fa": "کرج"
          },
          "meeting_point": "پلیس راه کرج-قزوین"
        }
      },
      "date": {
        "kind": "fixed",
        "start": "2026-10-15",
        "end": "2026-10-15",
        "start_jalali": {
          "y": 1405,
          "m": 7,
          "d": 23,
          "month_name": "مهر"
        },
        "start_datetime": "2026-10-15T05:45:00+03:30"
      },
      "price": {
        "kind": "exact",
        "per_person_irr": "27000000",
        "basis": "قیمت هر نفر"
      },
      "availability": {
        "status": "limited",
        "checked_at": "2026-10-12T11:10:21.761277+00:00"
      },
      "capabilities": {
        "live_quote": false
      },
      "quote_inputs": {
        "supported": false,
        "origins": [],
        "reason": "agency_unsupported"
      }
    }
  ]
}
```

All current offer-owned departures are in top-level `departures`; each offer also has `dates[]`. These two starts are distinct owned choices, not one combined تهران→کرج trip. Sending `origin_city_id:"place:thr"` restricts detail to the Tehran-owned offer. Other filters mark `matches_filters`/`matching_offer_ids` without hiding current alternatives for that origin. A fixed date is read from the selected offer; a quote-capable `on_request` offer requires user-selected dates.

### Agency warnings

At the actual capture both agencies were healthy, so `warnings:[]`. Querying the **same real catalog with a test clock advanced 86402 seconds** produced:

```json
[
  {
    "agency_id": "tahagasht",
    "code": "stale"
  },
  {
    "agency_id": "dalahoo",
    "code": "stale"
  }
]
```

This demonstrates the real expiry path, not a current production incident. The incompatible failed-agency rebuild regression generates:

```json
[{"agency_id":"dalahoo","code":"unavailable","reason":"projection_refresh_failed"}]
```

An agency with no indexed rows generates `{"agency_id":"dalahoo","code":"unavailable"}`. A recent failed normalization checkpoint generates `reason:"partial_refresh_failed"`. Unsupported active agency filters generate `code:"filter_unsupported", filter:"meal_plan"` (for example). Known facts still control matching. Healthy agencies remain usable; warnings are not new tour facts.

### V1/v2 rollout gate

The backend environment flag is **`TELEGRAM_TOURS_V2_ENABLED`**, default **false**. Only `1`, `true`, or `yes` (case insensitive) enable it. For local tests, `create_app(tours_v2_enabled=True)` is an explicit override. `/api/me` returns:

```json
{"features":{"tours_v2_enabled":false}}
```

The frontend chooses v2 only when this bootstrap value is true; otherwise it uses v1. Authenticated v2 calls while disabled return HTTP 503, `code:"tours_v2_disabled"`; missing authentication/CSRF still returns 401/403 first. Enabled v2 with an unprepared projection returns 503, `code:"catalog_unavailable"`. V1 and the quote endpoint are not gated. Do not enable the flag until code, successful backfill, smoke checks and the frontend are ready. Disabling the flag is the immediate route rollback. This change does not modify a deployed environment.

### Per-offer live quote inputs

Detail `offers[].quote_inputs` is authoritative for building the form. Supported Tahagasht offers expose `origins[]` (actual source `Location` objects), `request_defaults`, `required`, `constraints`, `selection_fields`, and `unsupported_fields`. Unsupported offers return `{supported:false,origins:[],reason:...}`. Only show the form when the selected offer's `capabilities.live_quote` **and** `quote_inputs.supported` are true. Dalahoo is unsupported.

| Form value | Quote request input |
|---|---|
| Detail tour identity | `tour_id` from `quote_inputs.request_defaults` / endpoint path |
| Agency | `agency_id:"tahagasht"` from defaults (endpoint enforces it) |
| Offer-owned source origin | One complete `quote_inputs.origins[]` object as `origin`; do not construct it from canonical city id |
| User-selected outbound/return ISO dates | `start_date`, `end_date`; optional `nights` must equal their difference |
| Stable local traveler ids, category, age | `party.travelers[]`; categories adult/child/infant |
| Allocation of each traveler exactly once | `party.rooms:[{traveler_ids:[...]}]` |
| Defaults nationality/currency | `nationality:"IR"`, `requested_currency:"IRR"` |
| Subsequent live hotel/flight choices | `accommodation_option_id = quote.hotels[].id`, `transport_option_id = quote.flights[].id` |

**Do not submit `offer_id`, a published accommodation id, `variant_id`, or `residency`.** The selected published offer owns the route/form context, not live inventory ids. The first request omits accommodation/transport selection ids; the result supplies valid live choices. No booked inventory or upstream request is produced by detail.

Limits mirror the existing provider: 1–3 rooms, at most 9 travelers; each room 1–4 adults and at most 3 non-adults; adult age at least 12 if supplied, child integer age 3–11, infant integer age 1–2. Age zero is currently unsupported. All traveler ids must be unique and allocated exactly once. Departure must be after the current **UTC date**, no more than 365 days ahead, and the stay 1–30 nights. Currency IRR, nationality IR, cabin Economy only. These are implemented quote constraints, not newly inferred booking capabilities.

Real request defaults came from `tahagasht:tour:445122d8781d88b124baa9dfcf5b` with its THR source origin. A first request derived from that detail is:

```json
{
  "agency_id": "tahagasht",
  "tour_id": "tahagasht:tour:445122d8781d88b124baa9dfcf5b",
  "origin": {
    "name": "تهران",
    "names_by_language": {
      "fa": "تهران",
      "en": "Tehran"
    },
    "aliases": [
      "ایران - تهران - همه فرودگاه ها",
      "تهران",
      "Tehran",
      "THR"
    ],
    "country_code": "IR",
    "city": "Tehran",
    "code": "THR",
    "code_system": "IATA",
    "external_ids": {}
  },
  "nationality": "IR",
  "requested_currency": "IRR",
  "start_date": "2026-10-23",
  "end_date": "2026-10-26",
  "party": {
    "travelers": [
      {
        "id": "adult-1",
        "category": "adult"
      },
      {
        "id": "adult-2",
        "category": "adult"
      }
    ],
    "rooms": [
      {
        "traveler_ids": [
          "adult-1",
          "adult-2"
        ]
      }
    ]
  }
}
```

Dates and traveler identifiers above are illustrative form selections, not a collected live quote. Keep the source origin unchanged; the backend revalidates availability and configuration at quote time.

## Projection lifecycle and deployment preparation

- **After crawl/import:** automatic only when the importer persists via `TourCatalog.save_bundle`; the product plus safe offer projection commit atomically. Source discovery/archive writes alone do not update search. A direct SQL import must explicitly rebuild.
- **After code/gazetteer revision or on first install:** manually run the command in “Prepare the catalog.” There is no request-time warm-up/rebuild and no automatic crawl when a search arrives. The isolated Arand hotel-rate preview uses `offer-search-6` for source-backed `offer_label` and corrected group-owned rate facts; its private catalog was rebuilt before serving. A later release must land the matching reader and projection version together, recapture affected Arand detail pages, re-normalize, and rebuild the target catalog before enabling that code.
- **Compatible agency refresh fails:** keep only still-fresh prior rows, warn, and continue other agencies. Failed incompatible revisions are agency-locally suppressed until a successful agency rebuild, with the same typed warning. Backfill exits nonzero on any failure; inspect its per-agency states.
- **Index missing/incompatible:** enabled v2 returns `projection_rebuild_needed` 503 with `rebuild_needed:true`; other catalog I/O failures remain `catalog_unavailable`. V1 continues. Source evidence older than 24 hours is excluded rather than served while waiting for a crawl. Expiry/version changes invalidate cached facets and page cursors independently of writes.
- **Warm cache:** optional authenticated meta call after successful backfill; first reads are measured in the benchmark. Meta/facets are bounded and version cached. No production token/session is needed by the rebuild CLI.

Deployment sequence: install backend changes → run offline streamed rebuild against the configured catalog when a new enabled provider needs historical bundles projected → verify every enabled agency state and v2 smoke checks in an isolated/authorized context → enable `TELEGRAM_TOURS_V2_ENABLED=1` together with the frontend rollout. Service operation remains controller-owned.

Geography review and measurements: [verification](../openspec/changes/archive/2026-10-12-improve-dalahoo-geography-and-v2-contract/verification.md), [30 new resolution samples](../openspec/changes/archive/2026-10-12-improve-dalahoo-geography-and-v2-contract/geography-coverage.json).

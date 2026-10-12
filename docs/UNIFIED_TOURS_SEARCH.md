# Unified Tours backend v2

The backend searches saved **Tahagasht and Dalahoo offers** together. Agency is a filter. Hipersia is excluded. These endpoints do not crawl, consume Maps quota, select inventory or calculate a payable quote. Existing v1 and `/api/tours/{id}/quote` are unchanged. The frontend has not switched to v2 yet.

## Prepare the catalog

```bash
.venv/bin/python scripts/rebuild_tour_search.py --catalog var/travel-catalog/catalog.sqlite3
```

The additive backfill reads one validated bundle at a time. Each agency commits independently; a failure preserves its preceding projection, produces a typed warning and exits nonzero. No source archive or immutable bundle version changes. Subsequent `TourCatalog.save_bundle` writes refresh just that product in the same transaction as its normalized entities. Increment `search_projection.VERSION` and repeat the backfill when changing projection or place-resolution rules. An absent/incompatible projection returns 503; v1 still works. This order does not authorize deployment or service restart.

## Routes

All routes require the existing Telegram session. POST routes require `X-CSRF-Token`.

| Route | Meaning |
|---|---|
| `GET /api/tours/v2/meta` | Agency names, evidence capabilities, current offer counts, current tour counts, source freshness and aggregate facets |
| `GET /api/tours/v2/places?q=تهران&limit=10` | Canonical name/English/alias autocomplete; only represented current places by default |
| `GET /api/tours/v2/places?q=Tabriz&include_empty=1` | Also include reviewed places with no current offers |
| `POST /api/tours/v2/search` | Filter, rank and page individual current offers |
| `POST /api/tours/v2/{tour_id}` | Published detail and current offer choices, optionally preselected by `offer_id` |

Meta `current_count` counts offers, while `current_tour_count` counts distinct products. Facet counts are distinct offers, never hotel rows or traveler-rate lines. Source freshness is not inventory confirmation. A failure or stale agency is identified in `warnings`; it does not hide healthy agencies.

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

An empty agency list means both active agencies. IDs come from meta/places, not guessed strings. Origin matching is exact against the offer's own evidenced city. An offer without owned origin uses evidenced product alternatives; selected alternatives are labelled `product_fallback`, and alternative origins never become sequential trip stops. Unknown meeting-point cities do not default to Tehran.

Within multi-select filters the values are OR alternatives. Different filter groups are AND constraints on the same offer. Destination matches an evidenced ordered stop or its resolved ancestors. A partially unresolved route cannot prove a contradiction merely because the selected city is absent from its resolved subset. A route whose country facts are all known can contradict a country constraint.

A known contradiction always excludes. Unknown active facts include with `match.unknown` in relaxed mode and exclude in strict mode. Explicit `unknown` availability or duration buckets can be requested directly. With a date range, on-request dates only appear when the toggle is enabled; they remain unknown dates, so strict date matching excludes them. No year or return date is fabricated.

Sort values: `best`, `price_asc`, `price_desc`, `departure`, `duration`. Best ordering is matched active predicate count descending, comparable **exact** base-price presence, listing freshness descending, IRR amount ascending, stable offer ID. Score is `matched / active` (1 with no predicates); matching groups are `query`, `origin_city`, `destination`, `date`, `duration`, `nights`, `trip_kind`, `transport`, `meal_plan`, `stars`, `price`, `availability`. Price sorts put unknown/noncomparable prices last and compare decimal strings exactly. Departure sorts use the earliest remaining eligible owned schedule. Duration sorts use evidenced nights then days with unknowns last.

### Search response

`results[]` contains `result_id`/`offer_id`, `tour_id`, agency, title, image or null, trip kind, route, date, duration, transport modes, hotel or null, meal plan or null, price, availability, match, freshness, capabilities and source URL. Decimal amounts are strings; dates are ISO with Jalali `{y,m,d,month_name}` parts. No formatted HTML, source payload, cookie or archive path is returned.

Additional fidelity fields:

- `dates[]`: every current schedule owned by this offer; `date` is its earliest representative.
- `route.order_known`: unordered source fallback sets stay explicitly unordered.
- `route.origin_alternatives`: fallback alternatives; no combined origin trip.
- `hotels[]` and `meal_plans[]`: complete associated combinations. A multi-hotel offer's singular `hotel` stays null rather than naming only its first hotel. Stars filtering uses the minimum of all associated known hotel ratings; a missing rating remains unknown. Meal matching uses the associated source stay codes.
- `price.completeness`, `requires_confirmation`, `additional_costs`, `components`: base rates stay distinct from unknown/extra costs and mixed currencies. An advertised base of zero does not make a tour with an unpriced mandatory ticket free.
- `date.end_derivation`: supplied return estimates retain their provenance.

`total` and `agency_counts` are fully filtered. Each facet is recomputed under the **other** active filters, omitting its own filter group. `applied` normalizes aliases/text, decimal strings and set ordering. `catalog_version` binds revision, eligibility transitions and refresh-status metadata. `next_cursor` is opaque and request/version-bound: unchanged requests page stable deterministic ordering; changed filters return 400; a changed version returns 409 with `code=catalog_changed`, prompting a fresh search. Maximum page size is 50.

### Detail

Body: search filters plus optional `offer_id`. A preselected offer must be current and belong to this tour/requested origin. Detail includes the existing product/variants/departures/hotels/stays/transport/source-link facts, all current offers in v2 shape, `preselected_offer_id`, itinerary days, services and capabilities. The original normalized offer facts remain in `published_offers`; clients must not confuse them with v2 `offers`. Non-origin filters identify `matching_offer_ids` while other current choices remain selectable within the requested origin. An inactive tour returns 404. Unsupported or stale live inventory is not invented.

Each detail offer includes `matches_filters`. Its matched/unknown facts and score are evaluated against the actual request even when it remains as an alternative outside the other active filters.

## Normalization and evidence

Agency-specific interpretation stays in each provider's `search_facts.py`; shared date/duration/price semantics live in `search_projection.py`. Legacy bundle models retain their meanings. Providers expose `CrawlerCapabilities.search_filters`.

- **Origins:** explicit source city/code/alias or reviewed exact address mapping only. Dalahoo's full Argentine Square address is evidenced as Tehran on source trip 33426. A shortened or different address does not inherit that mapping. Verbatim meeting points remain separate.
- **Places:** `core/search_places.json` contains reviewed Persian aliases with Natural Earth/source provenance. Ambiguous names such as مصر are not matched to Egypt or a village by guessing. Source-unique venue entries are restricted to reviewed Dalahoo executions, with country/region unknown if unproved. Unresolved nature stops retain their names and order. Region names retain supplied gazetteer spelling where a reviewed Persian name is absent.
- **Duration:** explicit counts only, never days-minus-one. Explicit one/half-day zero-night Dalahoo executions occupy one calendar-day bucket while retaining the original label. Buckets are `day_trip`, `1-3_nights`, `4-7_nights`, `8+_nights`, `flexible`, `unknown`.
- **Dates:** `user_selected` becomes `on_request`; fixed/window dates preserve explicit ISO values and `jdatetime` conversion. Unknown kinds/counts remain null. Offset-bearing published start times can expire a departure before the next day; these are not new live flight observations.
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

The benchmark uses a local in-process aiohttp server, disposable fixture-auth state and the real saved catalog. It reports HTTP p50/p95, cold observations, process CPU/RSS and coverage; it does not use production identities or browse/crawl. Bounds: one active SQLite worker per service, at most 16 admitted requests, two-second SQL budget, max 50 result payloads, at most 32 cache entries and 4 MiB serialized cache content, SQLite cache 4 MiB. Python object overhead and process baseline are additional; the reported RSS is measured, not a hard process cap. Cancellation waits for the admitted worker to exit. Idle retention is bounded, not zero.

Dated coverage, source captures, sanitized response example, resource results and limitations live in the change verification archive. Missing geo/date/hotel/inventory facts are explicit data gaps, not a claim of exhaustive location resolution or confirmed availability. No frontend, deployment or service restart is included.

Delivered evidence: [verification](../openspec/changes/archive/2026-10-12-unified-offer-search-v2/verification.md), [benchmark and example response](../openspec/changes/archive/2026-10-12-unified-offer-search-v2/benchmark.json), [scoped source captures](../openspec/changes/archive/2026-10-12-unified-offer-search-v2/source-evidence.json).

Final metadata correction and latest measurements/example: [follow-up verification](../openspec/changes/archive/2026-10-12-align-v2-agency-display-names/verification.md), [latest benchmark](../openspec/changes/archive/2026-10-12-align-v2-agency-display-names/benchmark.json).

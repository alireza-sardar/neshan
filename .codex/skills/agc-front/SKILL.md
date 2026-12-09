---
name: agc-front
description: "Integrate a registered agency crawler's validated bundles into Neshan's unified Tours search and Mini App, or debug an integrated agency's app data. Use after agc-init, not for building the source crawler."
---

# AGC Front — Unified Tours integration

Use this after an [$agc-init](../agc-init/SKILL.md) provider is registered and emits validated `NormalizedTourBundle`s. For app-data
defects in an integrated agency, start here; for source collection defects, also follow the parent [$agc](../agc/SKILL.md)
investigation rules. Work from the repo root, preserve unrelated work, and open an [OpenSpec change](../../../docs/OPENSPEC_WORKFLOW.md) before
implementation.

## Read the shared contract

Read [unified search](../../../docs/UNIFIED_TOURS_SEARCH.md) and the [agency framework](../../../openspec/specs/agency-framework/spec.md), [normalization](../../../openspec/specs/tour-normalization/spec.md), [catalog](../../../openspec/specs/tour-catalog/spec.md), [browser](../../../openspec/specs/telegram-tour-browser/spec.md) and [pricing](../../../openspec/specs/tour-query-pricing/spec.md) specs.
Trace the current [projection](../../../travel_crawlers/search_projection.py), [v2 reader](../../../travel_crawlers/search_v2.py), [places](../../../travel_crawlers/core/places.py), [catalog save path](../../../travel_crawlers/catalog.py) and [registry](../../../travel_crawlers/registry.py). Current code
and specs win over this checklist.

The projection retains **one row per owned offer**, while search may return one compact card per source-owned
travel family after every active filter has matched the same offer row: origin city and separate verbatim meeting point; every evidenced
stop in order and place resolution; `date.kind` (`fixed`, `window`, `on_request`, `unknown`);
nights/days/flexible and duration bucket; trip kind; comparable adult per-person IRR amount apart from price
kind/basis/original currency; availability status/checked time; `capabilities`; offer-owned `quote_inputs`; and
`image.generic`. Retain source associations, date/rate meaning, unknowns and provenance. A card does not certify
inventory.

## Use the current endpoints and boot contract

Check the route registrations in [telegram_app.py](../../../telegram_app.py) and the response shapes in the
[search contract](../../../docs/UNIFIED_TOURS_SEARCH.md); do not guess a `/detail` route or a new v2 quote endpoint.

| Endpoint | Consumer contract |
| --- | --- |
| `GET /api/meta` | Public shell configuration, including `tours_enabled`; no private tour data. |
| `POST /api/session` | Existing signed Telegram `init_data` login when supplied by the SDK. Preserve session validation; never fabricate live credentials. |
| `GET /api/me` | Authenticated bootstrap, CSRF and `features.tours_v2_enabled`. V2 requires authenticated + Tours enabled + this flag true; false/absent and guests use the existing v1 path. |
| `GET /api/tours/v2/meta` | `agencies[]`, names/capabilities/counts/freshness, aggregate facets and warnings. |
| `GET /api/tours/v2/places?q=…&limit=…` | **Object** `{items, catalog_version}`, not a bare array. Items include `id`, `kind`, reviewed `name_fa`, Persian/null `parent_name_fa` and `count`; `include_empty=1` is explicit. |
| `POST /api/tours/v2/search` | Filter body, family-level `results`, `option_summary`, `total`, `next_cursor`, `agency_counts`, `facets`, `applied`, `warnings`, `catalog_version`. Filters still match one indexed offer before grouping. IRR price bounds stay decimal strings; cursor is opaque and request/version-bound. |
| `POST /api/tours/v2/{tour_id}` | Detail plus current `offers[]`, offer-owned `quote_inputs`, and optional family `option_dates`/date-compatible `family_options`; body may include `offer_id`, ISO `option_date` and the active filter context. Consolidated choices retain their offer IDs. |
| `POST /api/tours/{id}/quote` | Legacy authenticated backend compatibility endpoint. The Mini App must not call it; interactive Tours data comes from the periodic catalog/projection refresh. |

Tour GETs require the session; protected POSTs also require same-origin and `X-CSRF-Token`. Preserve v1
`GET /api/tours/meta`, `POST /api/tours/search`, `POST /api/tours/{id}` and quote compatibility. Do not fetch v1
detail merely to build a v2 quote form: the v2 detail supplies its inputs. Do not submit published `offer_id`,
`variant_id`, `residency` or published hotel IDs to the quote endpoint. A detail read never books or quotes.

Handle 409 `catalog_changed` by refreshing the search, 503 `projection_rebuild_needed` with the updating/retry
state, and 503 `tours_v2_disabled` as a rollout/configuration condition. Distinguish other `catalog_unavailable`
errors; never rebuild the index or crawl on a UI request. Inspect the running feature value rather than assuming
the flag's default describes the deployment.

The shared [boot shell](../../../telegram_web/assets/boot-shell.js), [app boot](../../../telegram_web/assets/app.js)
and [gate](../../../telegram_web/assets/tours-gate.js) own startup. Preserve the deferred SDK, first-paint Map/Tours
feedback, tappable `aria-busy` Tours placeholder, connection/login/Tours stages, 12-second slow message and
30-second stopped/error retry. Native tab disabling must not prevent a loading-panel tap; `aria-disabled` describes
readiness. Authenticated ready dispatch precedes background Maps restoration. V2 assets download concurrently
with ordered execution and prefetched meta; metadata makes the tab usable while first results retain their own
skeleton. Keep retry attempt guards, filter hashes and guest/v1 fallback. Local `miniapp:*` performance marks are
diagnostics only, never telemetry. The shell runs before the deferred Telegram SDK: preserve the opaque
`tgWebApp*` launch hash without any history/hash rewrite until the SDK has read its parameters, including
pending tab taps and retry. Never log or serialize launch parameters into shareable filter state. Later
controller hash writers must remain gated behind SDK execution and the shell ready event.
A new agency must not add work to this boot path.

## Adapt the agency without inventing facts

- Inspect [Tahagasht facts](../../../travel_crawlers/agencies/tahagasht/search_facts.py) and [Dalahoo facts](../../../travel_crawlers/agencies/dalahoo/search_facts.py) as examples. Implement source-owned `search_facts.py` functions used
  by `offer_fact`: `FILTERS`, `origin_city`, `trip_kind`, `base_line`. Add `visited_regions`, `origin_evidence`,
  `unresolved_reason` or `transport_modes` only where evidenced.
- [Tahagasht `search_entities.py`](../../../travel_crawlers/agencies/tahagasht/search_entities.py) and [search_audit.py](../../../travel_crawlers/agencies/tahagasht/search_audit.py) illustrate dated source observations; they are not mandatory modules. Keep
  source parsing in its package. [Adapter registration](../../../travel_crawlers/agencies/dalahoo/adapter.py) and the shared registry must resolve to the same agency slug. Set `AgencySpec.name_fa`, `tours_enabled`, `search_adapter` and optional `display_order` in the agency-owned adapter; the registry entry is the sole shared onboarding edit. Keep registry imports free of browser/DB work.
- Map each offer's **own** origin, dates, stays, transport, rate components and availability. Fall back to
  product origins only when offer ownership is absent; never combine alternatives into a route. Preserve actual
  itinerary order, repeated visits and explicit returns. Connecting flights do not create destination stops.
  Unknown or ambiguous facts remain null or explicit `unknown`, never defaults chosen to pass or fail a filter.
- Treat each source-labelled rate/stay alternative as its own distinguishable offer when it has different
  members or prices. Carry its label, complete owned `accommodation_option` stays, room/traveler rates and
  original basis through the bundle and projection. Keep separately stated airfare, visa and other charges as
  priced or estimated additional components, with their exclusions and currencies; never present a partial
  base price as a payable total. An unavailable traveler category has no numeric rate. Do not assign a group
  star label to every hotel or fill unstated member city/nights. The [Arand correction](../../../openspec/changes/archive/2026-10-13-preserve-arand-hotel-rate-options/verification.md)
  demonstrates these boundaries without defining another source's extraction selectors.
- Set `FILTERS` for origin_city, destination, dates, duration, price, stars, meal_plan, transport and
  availability with `exact`/`partial`/`unsupported` evidence levels, plus boolean `live_quote`. Unsupported
  capability does not erase an evidenced individual value. Give the agency a reviewed Persian `name_fa`. Quote
  support requires an observed source configuration and an implemented backend, with offer-owned `quote_inputs`
  or `supported:false`. The reader's quote descriptor routing and the existing quote service currently support
  Tahagasht only; the common `quote_inputs` helper also exposes that service's implemented constraints. Inspect
  both routing and provider constraints, then specify a generic extension before advertising another live-quote provider.
- Use shared date/duration/price rules in `search_projection.py`: do not infer days from nights, convert foreign
  currency to IRR, select the cheapest unexplained rate, call a partial base a payable total, or attach an
  unowned hotel to a price. Mark evidenced placeholders/shared graphics with `image.generic`. Change shared
  semantics generically with regressions.

## Resolve geography and current eligibility

- Extend [reviewed places](../../../travel_crawlers/core/search_places.json) only from source or named public evidence, with exact fa/en aliases, country/region and
  provenance; keep stable IDs. Check [place resolution](../../../travel_crawlers/core/places.py), source-specific geography evidence and ambiguous names. No
  fuzzy match or unsupported threshold escalation. Preserve unresolved stop text/order and ambiguity. Report
  origin city `x/N`, resolved stops `y/Z`, ambiguous count, example evidence and unknowns. Audit every foreign
  parent: Persian country from evidenced `country_code`, otherwise null, never the city's English name.
- Admit only fresh positively evidenced current offers through the agency classifier, validated [`current_bundle`](../../../travel_crawlers/miniapp.py)
  and projection eligibility. Check listing/offer dates, enabled booking signals, sold-out/past overrides,
  24-hour listing freshness and failed/stale states. An empty upcoming filter cannot erase independent positive
  evidence; publication is not inventory confirmation. Failed or stale agencies get typed `warnings`; healthy
  agencies remain visible. Reconcile `current_bundle` product IDs with eligible projected offer IDs and explain
  timing differences.
- For sources with short-lived listing evidence, define a bounded recurring refresh before publication. Reuse a
  reviewed listed cohort with explicit request/time/pacing limits, isolate each agency's failure, and fail visibly
  if the cohort is missing or exceeds its bound. Keep new-tour inventory a separate reviewed operation.
- Preserve a source-owned agency registration channel as generic offer `booking.method`, `channel` and
  `requires_confirmation` facts only when a per-tour CTA and fresh positive product evidence support it. Map
  `on_request` capacity to the shared «ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت» label, with no agency branch,
  contact identifier or confirmed-seat claim. Keep unknown price basis indicative and noncomparable; preserve
  source price text, currency and separate extras. A fixed departure stays `date.kind=fixed` even when
  `availability.status=on_request` means capacity needs confirmation. Verify both facts through the projection and UI.
- Source geographic icons can describe destination context rather than departure. Read the owning label/
  narrative; keep ambiguous city/province meanings unknown. Resolve a meeting point only by an exact reviewed
  same-agency phrase with explicit city evidence, never an address substring or return-city inference.

## Extend the indexed API and prove the common UI

- Register the provider in [the shared registry](../../../travel_crawlers/registry.py) with its agency-owned `search_facts.py`; inspect `offer_fact`, `replace_product` and agency-isolated `rebuild` for the existing generic path. The reader derives accepted IDs, meta, warnings and facets from enabled registrations; the benchmark derives its cases and coverage from them. Do not add another slug/name list or frontend branch. If a source needs a new shared semantic, specify a generic contract change separately.
- A registered agency with zero projected rows remains in meta with a typed unavailable warning; a disabled agency's indexed rows stay stored but disappear from v2. Verify both states and that an invalid/disabled `agency_ids` value returns 422.
- Trace a representative multi-option tour from the source-owned bundle through projection, search and detail,
  then select **each** offer in the generic UI. Each choice must show only its own hotels and room/traveler
  prices, keep mixed-currency extras separate, omit unavailable amounts and unknown hotel facts, and retain
  readable RTL labels and digits. Compare offer counts and identities at each layer; do not merge alternatives
  just because tour/date match. Include single-option and no-hotel cases. A product count is not an offer count.
- When a source publishes many related date + hotel + rate combinations, keep each normalized product/offer
  bounded and lossless, then expose a stable source-owned `card_family_id`, a neutral `card_family_title`, and
  explicit `card_family_axes` such as `date`, `hotel`, `price`. Never create a giant normalized product merely
  for display. Search must apply every active predicate to one offer before grouping by agency + family. The
  compact card reports option counts; detail first selects a date, returns only hotels/rates compatible with
  that date, and then loads the selected product for full owned facts. Different stay lengths remain separate
  families unless the source itself defines them as one choice set. Providers without explicit cross-product
  family metadata use their normalized product identity, with owned departures, accommodations, transport and
  rates as option axes. The shared options API supports date-first and hotel-first queries, paginates at most 20
  accommodation/rate rows, and loads the exact selected product/offer for final detail. Test that no date, hotel,
  stars, meal or price can be borrowed across offers, and keep runtime UI code free of agency branches.
- When a selected date and accommodation publish multiple source-owned per-traveler `PriceLine`s, expose a
  bounded generic `party_pricing` block from those exact compatible offers. Preserve the source labels, traveler
  categories, age ranges, bed/occupancy semantics, coherent capacity, price kind, observation time and known
  currency components. The browser may sum counts locally with exact decimal arithmetic, but must require an
  adult, enforce known capacity, keep currencies separate and display a per-line breakdown. Passenger steppers
  never call the agency. If a price line owns a fixed search party such as two adults, expose that constraint and
  disable extrapolation with an explanation. Test mixed currencies and the relationship from date to traveler
  rows; implement this without an agency slug, name or source-field branch in runtime UI assets.
- Increment `search_projection.VERSION` when facts or place resolution change, landing writer and reader
  together. Backfill offline with [rebuild_tour_search.py](../../../scripts/rebuild_tour_search.py); never on a request. Incompatible projections yield 503
  `projection_rebuild_needed`. Check the stored version before HTTP/benchmark checks; report a mismatch rather
  than altering a shared catalog during a read-only audit. One agency's failed rebuild must not erase another's eligible rows. Verify
  the exact meta/places/search/detail routes above, warnings, zero-count facets, versioned cursors and v1 compatibility.
- Treat large option families as an indexed read-model problem. At roughly 100,000 owned offers, never group,
  sort or deserialize an entire date × hotel family during a search or option-page request. Precompute compact
  per-card summaries and contextual date/accommodation axes in the versioned offline projection, add composite
  relationship/page indexes, and retain the evidence rows as the authority. Mark aggregates dirty during
  incremental imports and publish one transactionally complete rebuild after the periodic refresh. Benchmark a
  read-only catalog with at least 100,000 offers and a 36,000-row family using
  [benchmark_tour_option_scale.py](../../../scripts/benchmark_tour_option_scale.py); require search below 1 s,
  a 20-row option page below 300 ms and the existing 256 KiB response bound. Report cold/max latency, payload,
  CPU and peak RSS, and identify synthetic scale evidence separately from source coverage.
- The UI treats agency as a filter chip, using **meta `name_fa` only** and capabilities. Inspect
  `telegram_web/assets/unified-tours.js`, `unified-tours-core.js`, `unified-tours-adapter.js`,
  `unified-tours.css` and `tours-gate.js` in the current checkout. Runtime assets must contain zero agency
  slugs/names/branches; demo agency data belongs in preview/test fixtures. Hide card images only when
  `image.generic` is true; no image leaves no empty box, and real images remain bounded lazy thumbnails.
- Verify the focus/tap destination picker (popular foreign/domestic facets, counts, searchable full list and
  `/places` type-ahead), consistent origin picker, removable selected chips and keyboard/ARIA behavior.
  Beyond eight agencies use the searchable agency checklist. Zero-count facet pills remain visible and
  disabled, with `aria-pressed` on available toggles. Preserve URL-hash filter state and detail-close scroll.
- Keep meeting points separate from route nodes; never render empty arrows or a stop identical to the meeting
  point. Display unknown dates as «تاریخ نامشخص» with «؟ تاریخ», not on-request dates. Unknown transport/filtered
  availability use compact unknown chips. A zero-night one-day trip reads «یک‌روزه», never «۰ شب». Group cards
  only within agency + source-owned family; providers without explicit family metadata fall back to the product.
  Date variants remain selectable, while genuinely different offers stay separate unless the family contract
  exposes their exact dependent relationship. Detail radio cards for fewer than eight choices retain full
  price-kind labels; consolidate identical choices with an explanatory note and preserve backend offer IDs.
- Compact only consecutive repeated display names in the route summary; expanded stops and grouping data retain
  the complete source order and nonconsecutive returns. Suppress an on-request badge only when its confirmation
  message already appears in the generic booking line; distinct limited/sold-out statuses remain visible.
  Result agency totals come from positive filtered `agency_counts`, including later pages, rather than meta size.
- Treat the periodic crawler as the interaction boundary. Dates, hotels, rooms, flights, traveler price rows,
  capacity, availability and observation times used by the Mini App must already exist in the saved catalog and
  projection. Search, option selection and party arithmetic must never call an agency site, browser transport or
  the legacy quote endpoint. Keep mixed currencies separate, show the cached observation time and provide the
  public source link for confirmation. Missing combinations remain unknown until the next scheduled refresh.
  The Maps source badge is hidden on unified Tours and retained on Map. Any needed UI change must be generic and
  specified before implementation.

## Evidence and deploy handoff

In `verification.md`, report each filter with a representative request value and
**match / contradiction / unknown / unsupported** counts; include geography and current-offer denominators. Test endpoint contracts, owned
origins/associations, strict versus relaxed unknown handling, per-agency failure isolation and v1 unchanged. Do
not treat unsupported capability as zero known offer facts. Run focused tests, then
`.venv/bin/python -m unittest discover -s tests -v`.
In the private preview, inspect each evidenced booking method and distinct source template through a card and
detail, while also checking unaffected agencies. Verify registration and cart labels without opening a contact
channel, adding to cart or submitting payment.

Use the existing operator Chrome/CDP lane to capture the unified UI in an **owned tab** at 390 px, light and
dark; park any window you create tiny at the lower-left immediately as directed by the parent `$agc` skill,
independently of the emulated viewport. Preserve operator tabs and session. Record actual scope/screenshots or
keep required live checks pending.
For an authorized deployed check, read the current public URL from `var/telegram/public-url.json`; do not reuse
an old tunnel address or report a private preview as a live check.
For authorized deploy verification with v2 enabled, also run
`.venv/bin/python scripts/check_telegram_launch_hash_ui.py`. It reads that public URL, reuses the existing
authorized deployment signer internally and opens a fresh **owned context** on operator CDP, without
pre-seeding a session. Require real SDK initData, successful session login, explicitly hidden guest state,
unified Tours and current cards. It blocks unrelated Maps endpoints and closes only its own context;
output is sanitized status/count evidence under `var/health/telegram-launch-hash/`. Never print signed
hashes, initData, cookies, raw navigation errors or traces. If the lane is busy or this check fails,
report pending/failure; a cookie-authenticated check or preview SDK shim cannot replace it.
The main checkout's `telegram_web/` is served live: make UI edits in a new worktree/branch from current main,
preview on a separate loopback port with a private catalog copy, and keep generated databases/captures out of
commits. The existing [preview runner](../../../scripts/serve_unified_tours_preview.py) uses a disposable local
session; never add a production auth bypass. For startup changes, use [boot checks](../../../scripts/check_boot_loading_ui.py)
and [loopback boot preview](../../../scripts/serve_boot_loading_preview.py), including loading, slow/error retry,
light/dark and flag-off/guest. Separate throttled browser first-paint/tab-ready/results timings from API compute
benchmarks. Synthetic SDK/Maps workloads are diagnostic fixtures, never live user observations. Do not request a live
agency quote from Mini App verification; never submit a booking.
Benchmark with [benchmark_tour_search.py](../../../scripts/benchmark_tour_search.py): search p95 < 500 ms, meta < 200 ms on a representative current catalog. Record
workload, catalog version, CPU, peak RSS, requests, concurrency and limitations. This local benchmark does not
crawl. Never mark skipped or stale-projection checks passed.

Strictly validate OpenSpec, archive completed deltas and validate canonical specs. When the work order requires
preview approval before archive/merge, keep its change active until that approval. A preview-only direction
remains preview-only until the owner changes it; never report a private preview as deployed. For production,
measure a fresh eligible cohort rather than assuming preview counts persist. Stage a private copy of the catalog
and a rollback copy of the live catalog; run any selective recapture and normalization, then rebuild the offer
projection with the same agency enablement as the target service. Verify the matching projection reader/version,
source-owned offers and unaffected agencies before replacement. Configure `TELEGRAM_TOURS_V2_ENABLED` and the
agency enablement consistently in the service and recurring refresh path, so new offers remain current. Use the
guarded [Telegram deploy script](../../../scripts/deploy_telegram_tours.py) when authorized; defer restart while
active Maps jobs require it. Afterward check the public shell, authenticated or isolated v2 meta/search/detail,
v1 and capability-gated quote, plus rollback readiness. For a scheduled short-lived cohort, inspect the first
completed timer run's per-agency result and a fresh eligible count, stale flag, warnings and projection version;
report a pending run rather than assuming that a one-time import will stay current. Attribute controller-supplied
production observations separately from checks you reproduced. An unauthenticated v2 401 is expected, not evidence of
v2 search health. The [Arand staged rollout](../../../openspec/changes/archive/2026-10-13-deploy-arand-unified-tours/verification.md)
is a dated example. Execute deployment when the current work order or prior owner approval authorizes it;
otherwise hand off the concrete plan and report pending checks.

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

The UI consumes **one result per owned offer**: origin city and separate verbatim meeting point; every evidenced
stop in order and place resolution; `date.kind` (`fixed`, `window`, `on_request`, `unknown`);
nights/days/flexible and duration bucket; trip kind; comparable adult per-person IRR amount apart from price
kind/basis/original currency; availability status/checked time; `capabilities`; offer-owned `quote_inputs`; and
`image.generic`. Retain source associations, date/rate meaning, unknowns and provenance. A card does not certify
inventory.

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
- Set `FILTERS` for origin_city, destination, dates, duration, price, stars, meal_plan, transport and
  availability with `exact`/`partial`/`unsupported` evidence levels, plus boolean `live_quote`. Unsupported
  capability does not erase an evidenced individual value. Give the agency a reviewed Persian `name_fa`. Quote
  support requires an observed source configuration and an implemented backend, with offer-owned `quote_inputs`
  or `supported:false`. The current `search_v2.quote_inputs` path is Tahagasht-specific: extend it generically
  and specify that behavior before advertising another live-quote provider.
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

## Extend the indexed API and prove the common UI

- Register the provider in [the shared registry](../../../travel_crawlers/registry.py) with its agency-owned `search_facts.py`; inspect `offer_fact`, `replace_product` and agency-isolated `rebuild` for the existing generic path. The reader derives accepted IDs, meta, warnings and facets from enabled registrations; the benchmark derives its cases and coverage from them. Do not add another slug/name list or frontend branch. If a source needs a new shared semantic, specify a generic contract change separately.
- A registered agency with zero projected rows remains in meta with a typed unavailable warning; a disabled agency's indexed rows stay stored but disappear from v2. Verify both states and that an invalid/disabled `agency_ids` value returns 422.
- Increment `search_projection.VERSION` when facts or place resolution change, landing writer and reader
  together. Backfill offline with [rebuild_tour_search.py](../../../scripts/rebuild_tour_search.py); never on a request. Incompatible projections yield 503
  `projection_rebuild_needed`. Check the stored version before HTTP/benchmark checks; report a mismatch rather
  than altering a shared catalog during a read-only audit. One agency's failed rebuild must not erase another's eligible rows. Verify
  `/meta`, `/places`, `/search`, `/detail`, warnings, zero-count facets, versioned cursors and v1 compatibility.
- The UI treats agency as a filter chip, using `name_fa` and capabilities. On branch `unified-tours-ui` (and
  after merge), inspect `telegram_web/assets/unified-tours.js`, `unified-tours-core.js`,
  `unified-tours-adapter.js`, `unified-tours.css`, `tours-gate.js` and `TELEGRAM_TOURS_V2_ENABLED` (default
  off). Beyond eight agencies the picker is searchable. Verify facets, honest cards and ✓/؟ match badges,
  distinguishable or consolidated detail offers, and quote controls only when supported. Any needed UI change
  must be generic, with its own OpenSpec change.

## Evidence and deploy handoff

In `verification.md`, report each filter with a representative request value and
**match / contradiction / unknown / unsupported** counts; include geography and current-offer denominators. Test endpoint contracts, owned
origins/associations, strict versus relaxed unknown handling, per-agency failure isolation and v1 unchanged. Do
not treat unsupported capability as zero known offer facts. Run focused tests, then
`.venv/bin/python -m unittest discover -s tests -v`.

Use the existing operator Chrome/CDP lane to capture the unified UI in an **owned tab** at 390 px, light and
dark; preserve operator tabs and session. Record actual scope/screenshots or keep required live checks pending.
Benchmark with [benchmark_tour_search.py](../../../scripts/benchmark_tour_search.py): search p95 < 500 ms, meta < 200 ms on a representative current catalog. Record
workload, catalog version, CPU, peak RSS, requests, concurrency and limitations. This local benchmark does not
crawl. Never mark skipped or stale-projection checks passed.

Strictly validate OpenSpec, archive completed deltas and validate canonical specs. Hand the controller a
reviewable plan: merge the unified UI branch if separate, deploy matching reader/writer code, offline rebuild,
configure `TELEGRAM_TOURS_V2_ENABLED` in the service environment, run the guarded
[Telegram deploy script](../../../scripts/deploy_telegram_tours.py), smoke
meta/search/detail/UI/v1/quote/warnings, and roll back flag/code/projection compatibly. Stop before deploy or
service restart until controller approval; report pending checks.

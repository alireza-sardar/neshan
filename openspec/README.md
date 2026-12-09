# Project capability specifications

This is the canonical behavior index for the Neshan/Google Maps utilities, agency crawler/catalog and Telegram app. Read [the mandatory workflow](../docs/OPENSPEC_WORKFLOW.md) and [repository policy](../AGENTS.md) before any feature or system change.

## Baseline and evidence

Adopted on 2026-10-11: **25 capabilities, 148 requirements, 231 scenarios**. Existing features are documented retrospectively; the mandatory workflow policy is the new delivered change. Runtime code, credentials, data and services were not changed by this adoption.

The [adoption proposal](changes/archive/2026-10-11-baseline-existing-neshan-system/proposal.md), [design](changes/archive/2026-10-11-baseline-existing-neshan-system/design.md), [tasks](changes/archive/2026-10-11-baseline-existing-neshan-system/tasks.md), [manual review](changes/archive/2026-10-11-baseline-existing-neshan-system/manuals-review.md) and [verification](changes/archive/2026-10-11-baseline-existing-neshan-system/verification.md) preserve the reasoning and actual checks.

Source and verification links below are starting points, not a claim that every scenario has an automated test. Browser audits, deployment behavior and OpenSpec process rules also need source/manual review. Live source observations remain dated evidence.

The [permanent agency crawler rules](../AGENTS.md#mandatory-agency-crawler-architecture-and-investigation) require shared ABC compliance, known-profile Playwright/CDP observation for implementation/debugging and efficient collection with explicit CPU/memory management. The [source quality gate](../docs/AGENCY_SOURCE_QUALITY.md) adds qualification, current-offer evidence and prose extraction criteria. Their [policy change and verification](changes/archive/2026-10-11-establish-agency-crawler-rules/verification.md) record the earlier documentation scope and limits.

## Capability inventory

| Capability | Contract | Requirements / scenarios |
| --- | --- | --- |
| [browser-session](specs/browser-session/spec.md) | Attach to the operator browser while protecting existing tabs and private browser identity. | 4 / 6 |
| [geographic-scoping](specs/geographic-scoping/spec.md) | Resolve local geographic catalogs and enforce explicitly selected approximate areas. | 6 / 10 |
| [neshan-discovery](specs/neshan-discovery/spec.md) | Discover source search candidates using observed Neshan web contracts and a bounded geographic queue. | 5 / 9 |
| [neshan-enrichment](specs/neshan-enrichment/spec.md) | Collect available public Neshan facts and bounded resources with explicit source and completeness metadata. | 5 / 8 |
| [crawl-checkpoints](specs/crawl-checkpoints/spec.md) | Preserve provider-scoped observations and unfinished work across budgets, errors and restarts. | 6 / 9 |
| [crawl-pacing](specs/crawl-pacing/spec.md) | Coordinate browser access and preserve provider rate-limit state across invocations. | 4 / 5 |
| [neshan-api](specs/neshan-api/spec.md) | Expose Neshan CLI/library and loopback HTTP search with validated inputs and honest partial results. | 5 / 8 |
| [google-discovery](specs/google-discovery/spec.md) | Collect Google Maps candidates through controlled UI searches and recognized public response/DOM observations. | 6 / 8 |
| [google-enrichment](specs/google-enrichment/spec.md) | Collect identity-associated public Google place resources with durable progress and conservative completeness. | 8 / 15 |
| [google-ranking](specs/google-ranking/spec.md) | Explain product-derived sorting of source candidates without implying Google verification or private analytics. | 6 / 8 |
| [google-api](specs/google-api/spec.md) | Provide bounded Google Maps CLI and loopback HTTP search, geographic catalogs and browser readiness. | 6 / 8 |
| [crawler-audits](specs/crawler-audits/spec.md) | Produce reproducible sanitized evidence for protocol behavior, state integrity and bounded acceptance. | 5 / 10 |
| [agency-framework](specs/agency-framework/spec.md) | Qualify sources and register collectors behind shared discovery, narrative extraction and command contracts. | 8 / 21 |
| [tahagasht-archive](specs/tahagasht-archive/spec.md) | Retain a resumable scoped archive of public Tahagasht pages, category cards, articles and source evidence. | 5 / 7 |
| [hipersia-archive](specs/hipersia-archive/spec.md) | Retain the retired Hipersia implementation and historical evidence without active registration or collection. | 6 / 31 |
| [dalahoo-archive](specs/dalahoo-archive/spec.md) | Collect bounded Dalahoo public departures, preserve source ownership and publish only individually qualified offers. | 6 / 25 |
| [arand-tour-crawler](specs/arand-tour-crawler/spec.md) | Discover Arand's tour candidates and publish only fresh, source-qualified normalized executions under bounded collection. | 4 / 21 |
| [narvan-tour-crawler](specs/narvan-tour-crawler/spec.md) | Archive and normalize bounded Narvan tour candidates while withholding offers without evidenced booking and traveler price basis. | 4 / 16 |
| [tahagasht-search-observations](specs/tahagasht-search-observations/spec.md) | Preserve explicitly performed dated flight/hotel searches independently of published tour package offers. | 4 / 4 |
| [tour-normalization](specs/tour-normalization/spec.md) | Represent tours as validated source-based products, choices, departures, transport, prices and evidence. | 8 / 13 |
| [tour-current-availability](specs/tour-current-availability/spec.md) | Admit only tours supported by fresh positive source evidence while excluding sold-out and expired offers. | 9 / 22 |
| [tour-catalog](specs/tour-catalog/spec.md) | Store validated immutable tour history and serve interoperable source/evidence interfaces separately from raw agency archives. | 6 / 8 |
| [tour-query-pricing](specs/tour-query-pricing/spec.md) | Filter coherent offer choices and calculate only supported published costs for an exact traveler party. | 6 / 10 |
| [telegram-auth](specs/telegram-auth/spec.md) | Authenticate Telegram users and protect private job/tour access and mutations. | 5 / 8 |
| [telegram-search-jobs](specs/telegram-search-jobs/spec.md) | Run bounded serialized city searches with durable per-user quota, cancellation and partial-result recovery. | 7 / 12 |
| [telegram-results](specs/telegram-results/spec.md) | Present private live/cached Maps results in the Persian interface and allow quota-free saved-result exploration. | 7 / 9 |
| [telegram-tour-browser](specs/telegram-tour-browser/spec.md) | Browse current tour offers with exact routes and filters; show the agency-neutral unified v2 UI only when enabled, preserving the Tahagasht v1 default. | 32 / 127 |
| [deployment-operations](specs/deployment-operations/spec.md) | Operate the local Telegram service, bot/tunnel integration and scheduled catalog refresh with explicit deployment limits. | 10 / 25 |
| [openspec-workflow](specs/openspec-workflow/spec.md) | Require reviewable OpenSpec artifacts for every future project change and keep canonical behavior synchronized with verified work. | 7 / 17 |

## End-to-end flows

1. Read-only shared Chrome attachment → exact geographic scope → Neshan or Google discovery → resumable enrichment → checkpoints/export/API → explained Google rankings.
2. Signed Telegram identity → validated city/query → atomic quota and queue → serialized Maps worker → private streaming/saved results → cancellation/cleanup.
3. Agency registration and scope → private raw page/card/search observations → source normalization → validated SQLite catalog and field evidence → coherent offer query/party pricing.
4. Fresh main-list availability audit across exact origins → checked native filter plus independent qualifying evidence → current-only authenticated tour search/facets/details → exact locations and all evidenced route stops with arrows.
5. User service/tunnel/bot menu and scheduled tour refresh → preserve browser/session/jobs/credentials → audited changes through the mandatory OpenSpec workflow.

## Source and verification map

### browser-session

Implementation / policy: [neshan_transport.py](../neshan_transport.py), [google_maps_browser.py](../google_maps_browser.py), [travel_crawlers/core/browser.py](../travel_crawlers/core/browser.py).

Verification / supporting evidence: [tests/test_search.py](../tests/test_search.py), [tests/test_google_health.py](../tests/test_google_health.py), [tests/test_travel_crawlers.py](../tests/test_travel_crawlers.py).

### geographic-scoping

Implementation / policy: [neshan_regions.py](../neshan_regions.py), [google_maps_regions.py](../google_maps_regions.py), [neshan_crawl.py](../neshan_crawl.py), [neshan_data/__init__.py](../neshan_data/__init__.py), [scripts/build_global_geography.py](../scripts/build_global_geography.py).

Verification / supporting evidence: [tests/test_provinces.py](../tests/test_provinces.py), [tests/test_global_regions.py](../tests/test_global_regions.py), [tests/test_search.py](../tests/test_search.py).

### neshan-discovery

Implementation / policy: [neshan_search.py](../neshan_search.py), [neshan_crawl.py](../neshan_crawl.py), [neshan_transport.py](../neshan_transport.py), [neshan_fields.py](../neshan_fields.py).

Verification / supporting evidence: [tests/test_search.py](../tests/test_search.py), [tests/test_enhancements.py](../tests/test_enhancements.py), [tests/test_provinces.py](../tests/test_provinces.py).

### neshan-enrichment

Implementation / policy: [neshan_crawl.py](../neshan_crawl.py), [neshan_fields.py](../neshan_fields.py), [neshan_store.py](../neshan_store.py).

Verification / supporting evidence: [tests/test_enhancements.py](../tests/test_enhancements.py).

### crawl-checkpoints

Implementation / policy: [neshan_store.py](../neshan_store.py), [neshan_crawl.py](../neshan_crawl.py), [google_maps_search.py](../google_maps_search.py), [google_maps_enrichment.py](../google_maps_enrichment.py).

Verification / supporting evidence: [tests/test_search.py](../tests/test_search.py), [tests/test_enhancements.py](../tests/test_enhancements.py), [tests/test_google_maps.py](../tests/test_google_maps.py), [tests/test_global_regions.py](../tests/test_global_regions.py).

### crawl-pacing

Implementation / policy: [neshan_transport.py](../neshan_transport.py), [google_maps_browser.py](../google_maps_browser.py), [travel_crawlers/core/pacing.py](../travel_crawlers/core/pacing.py).

Verification / supporting evidence: [tests/test_enhancements.py](../tests/test_enhancements.py), [tests/test_google_health.py](../tests/test_google_health.py), [tests/test_api.py](../tests/test_api.py).

### neshan-api

Implementation / policy: [neshan_search.py](../neshan_search.py), [neshan_api.py](../neshan_api.py).

Verification / supporting evidence: [tests/test_api.py](../tests/test_api.py), [tests/test_provinces.py](../tests/test_provinces.py), [tests/test_enhancements.py](../tests/test_enhancements.py).

### google-discovery

Implementation / policy: [google_maps_browser.py](../google_maps_browser.py), [google_maps_fields.py](../google_maps_fields.py), [google_maps_search.py](../google_maps_search.py).

Verification / supporting evidence: [tests/test_google_maps.py](../tests/test_google_maps.py), [tests/test_google_health.py](../tests/test_google_health.py), [tests/test_google_capture.py](../tests/test_google_capture.py).

### google-enrichment

Implementation / policy: [google_maps_enrichment.py](../google_maps_enrichment.py), [google_maps_fields.py](../google_maps_fields.py), [google_maps_browser.py](../google_maps_browser.py).

Verification / supporting evidence: [tests/test_google_maps.py](../tests/test_google_maps.py), [tests/test_google_capture.py](../tests/test_google_capture.py), [tests/test_google_health.py](../tests/test_google_health.py).

### google-ranking

Implementation / policy: [google_maps_ranking.py](../google_maps_ranking.py), [google_maps_fields.py](../google_maps_fields.py), [google_maps_search.py](../google_maps_search.py).

Verification / supporting evidence: [tests/test_google_ranking.py](../tests/test_google_ranking.py), [tests/test_google_capture.py](../tests/test_google_capture.py).

### google-api

Implementation / policy: [google_maps_search.py](../google_maps_search.py), [google_maps_api.py](../google_maps_api.py), [google_maps_ranking.py](../google_maps_ranking.py).

Verification / supporting evidence: [tests/test_google_maps.py](../tests/test_google_maps.py), [tests/test_google_health.py](../tests/test_google_health.py), [tests/test_google_ranking.py](../tests/test_google_ranking.py), [tests/test_global_regions.py](../tests/test_global_regions.py).

### crawler-audits

Implementation / policy: [scripts/audit_browser.py](../scripts/audit_browser.py), [scripts/audit_google_browser.py](../scripts/audit_google_browser.py), [scripts/audit_google_export.py](../scripts/audit_google_export.py), [scripts/check_google_health.py](../scripts/check_google_health.py), [travel_crawlers/agencies/tahagasht/verify.py](../travel_crawlers/agencies/tahagasht/verify.py).

Verification / supporting evidence: [tests/test_search.py](../tests/test_search.py), [tests/test_google_health.py](../tests/test_google_health.py), [tests/test_tahagasht.py](../tests/test_tahagasht.py), [tests/test_travel_catalog.py](../tests/test_travel_catalog.py).

### agency-framework

Implementation / policy: [travel_crawlers/base.py](../travel_crawlers/base.py), [travel_crawlers/models.py](../travel_crawlers/models.py), [travel_crawlers/registry.py](../travel_crawlers/registry.py), [travel_crawlers/cli.py](../travel_crawlers/cli.py), [travel_crawlers/core/paths.py](../travel_crawlers/core/paths.py), [agency source quality gate](../docs/AGENCY_SOURCE_QUALITY.md).

Verification / supporting evidence: [tests/test_travel_crawlers.py](../tests/test_travel_crawlers.py), [tests/test_travel_catalog.py](../tests/test_travel_catalog.py).

### tahagasht-archive

Implementation / policy: [travel_crawlers/agencies/tahagasht/scope.py](../travel_crawlers/agencies/tahagasht/scope.py), [travel_crawlers/agencies/tahagasht/store.py](../travel_crawlers/agencies/tahagasht/store.py), [travel_crawlers/agencies/tahagasht/crawl.py](../travel_crawlers/agencies/tahagasht/crawl.py), [travel_crawlers/agencies/tahagasht/tours.py](../travel_crawlers/agencies/tahagasht/tours.py), [travel_crawlers/agencies/tahagasht/wordpress.py](../travel_crawlers/agencies/tahagasht/wordpress.py), [travel_crawlers/agencies/tahagasht/extract.py](../travel_crawlers/agencies/tahagasht/extract.py), [travel_crawlers/core/robots.py](../travel_crawlers/core/robots.py), [travel_crawlers/core/sitemap.py](../travel_crawlers/core/sitemap.py).

Verification / supporting evidence: [tests/test_tahagasht.py](../tests/test_tahagasht.py), [tests/test_tahagasht_availability.py](../tests/test_tahagasht_availability.py).

### dalahoo-archive

Implementation / policy: [provider](../travel_crawlers/agencies/dalahoo/provider.py), [collector](../travel_crawlers/agencies/dalahoo/http.py), [grouped parsing](../travel_crawlers/agencies/dalahoo/extract.py), [normalization](../travel_crawlers/agencies/dalahoo/normalize.py), [scope and qualification](../docs/DALAHOO_CRAWLER.md).

Verification / supporting evidence: [provider regressions](../tests/test_dalahoo_provider.py), [candidate qualification regressions](../tests/test_dalahoo_qualification.py), [candidate examination report](../docs/DALAHOO_CANDIDATE_QUALIFICATION.md), [sanitized fixtures and manifest](../tests/fixtures/dalahoo/README.md), [operator CDP comparison](../scripts/verify_dalahoo_provider.py), [source diagnostic](../scripts/audit_dalahoo_source.py).

### arand-tour-crawler

Implementation / policy: [provider](../travel_crawlers/agencies/arand/provider.py), [source parser](../travel_crawlers/agencies/arand/extract.py), [normalizer](../travel_crawlers/agencies/arand/normalize.py), [reviewed routes](../travel_crawlers/agencies/arand/route_reviews.json), [source qualification report](../docs/ARAND_CRAWLER.md).

Verification / supporting evidence: [source-shaped regressions](../tests/test_arand_provider.py), [archived change evidence](changes/archive/2026-10-13-onboard-arand-tour/verification.md).

### narvan-tour-crawler

Implementation / policy: [provider](../travel_crawlers/agencies/narvan/provider.py), [HTML templates](../travel_crawlers/agencies/narvan/extract.py), [normalization](../travel_crawlers/agencies/narvan/normalize.py), [reviewed routes](../travel_crawlers/agencies/narvan/route_reviews.json), [source qualification](../docs/NARVAN_CRAWLER.md).

Verification / supporting evidence: [source-shaped regressions](../tests/test_narvan.py), [source fixtures](../tests/fixtures/narvan/), [change evidence](changes/archive/2026-10-14-onboard-narvan-ecotour/verification.md).

### hipersia-archive

Hipersia is retired from active agency dispatch and catalog import. The links below
document the retained historical implementation, source evidence and regressions.

Implementation / policy: [Hipersia provider](../travel_crawlers/agencies/hipersia/provider.py), [collector](../travel_crawlers/agencies/hipersia/crawl.py), [parsers](../travel_crawlers/agencies/hipersia/extract.py), [archive](../travel_crawlers/agencies/hipersia/store.py), [mapping](../travel_crawlers/agencies/hipersia/normalize.py), [usage](../docs/HIPERSIA_CRAWLER.md).

Verification / supporting evidence: [tests/test_hipersia.py](../tests/test_hipersia.py), [relationship regressions](../tests/test_hipersia_relationships.py), [lifecycle regressions](../tests/test_hipersia_lifecycle.py), [sanitized fixtures](../tests/fixtures/hipersia/README.md), [known-profile CDP audit](../scripts/audit_hipersia.py).

Tours filter evidence: [congruence matrix and enablement prerequisites](../docs/HIPERSIA_FILTER_CONGRUENCE.md), [filter regressions](../tests/test_hipersia_filters.py), [bounded offline/CDP diagnostic](../scripts/audit_hipersia_filters.py).

### tahagasht-search-observations

Implementation / policy: [travel_crawlers/agencies/tahagasht/search_audit.py](../travel_crawlers/agencies/tahagasht/search_audit.py), [travel_crawlers/agencies/tahagasht/search_entities.py](../travel_crawlers/agencies/tahagasht/search_entities.py), [travel_crawlers/agencies/tahagasht/entities.py](../travel_crawlers/agencies/tahagasht/entities.py).

Verification / supporting evidence: [tests/test_tahagasht.py](../tests/test_tahagasht.py).

### tour-normalization

Implementation / policy: [travel_crawlers/domain.py](../travel_crawlers/domain.py), [travel_crawlers/normalization.py](../travel_crawlers/normalization.py), [travel_crawlers/agencies/tahagasht/normalize.py](../travel_crawlers/agencies/tahagasht/normalize.py), [travel_crawlers/agencies/tahagasht/provider.py](../travel_crawlers/agencies/tahagasht/provider.py).

Verification / supporting evidence: [tests/test_travel_catalog.py](../tests/test_travel_catalog.py), [tests/test_telegram_tours.py](../tests/test_telegram_tours.py).

### tour-current-availability

Implementation / policy: [travel_crawlers/agencies/tahagasht/availability.py](../travel_crawlers/agencies/tahagasht/availability.py), [travel_crawlers/agencies/tahagasht/tours.py](../travel_crawlers/agencies/tahagasht/tours.py), [travel_crawlers/agencies/tahagasht/normalize.py](../travel_crawlers/agencies/tahagasht/normalize.py), [travel_crawlers/miniapp.py](../travel_crawlers/miniapp.py).

Verification / supporting evidence: [tests/test_tahagasht_availability.py](../tests/test_tahagasht_availability.py), [tests/test_travel_catalog.py](../tests/test_travel_catalog.py), [tests/test_telegram_tours.py](../tests/test_telegram_tours.py).

### tour-catalog

Implementation / policy: [travel_crawlers/catalog.py](../travel_crawlers/catalog.py), [travel_crawlers/catalog_verify.py](../travel_crawlers/catalog_verify.py), [travel_crawlers/catalog_cli.py](../travel_crawlers/catalog_cli.py), [travel_crawlers/catalog_api.py](../travel_crawlers/catalog_api.py), [travel_crawlers/domain.py](../travel_crawlers/domain.py).

Verification / supporting evidence: [tests/test_travel_catalog.py](../tests/test_travel_catalog.py).

### tour-query-pricing

Implementation / policy: [travel_crawlers/service.py](../travel_crawlers/service.py), [travel_crawlers/domain.py](../travel_crawlers/domain.py), [travel_crawlers/miniapp.py](../travel_crawlers/miniapp.py).

Verification / supporting evidence: [tests/test_travel_catalog.py](../tests/test_travel_catalog.py), [tests/test_telegram_tours.py](../tests/test_telegram_tours.py).

### telegram-auth

Implementation / policy: [telegram_app.py](../telegram_app.py), [telegram_bot.py](../telegram_bot.py).

Verification / supporting evidence: [tests/test_telegram_app.py](../tests/test_telegram_app.py), [tests/test_telegram_controls.py](../tests/test_telegram_controls.py), [tests/test_telegram_tours.py](../tests/test_telegram_tours.py).

### telegram-search-jobs

Implementation / policy: [telegram_app.py](../telegram_app.py).

Verification / supporting evidence: [tests/test_telegram_app.py](../tests/test_telegram_app.py), [tests/test_telegram_controls.py](../tests/test_telegram_controls.py).

### telegram-results

Implementation / policy: [telegram_app.py](../telegram_app.py), [telegram_web/index.html](../telegram_web/index.html), [google_maps_ranking.py](../google_maps_ranking.py).

Verification / supporting evidence: [tests/test_telegram_app.py](../tests/test_telegram_app.py), [tests/test_telegram_controls.py](../tests/test_telegram_controls.py), [scripts/check_telegram_ui.py](../scripts/check_telegram_ui.py), [scripts/check_telegram_controls_ui.py](../scripts/check_telegram_controls_ui.py).

### telegram-tour-browser

Implementation / policy: [travel_crawlers/miniapp.py](../travel_crawlers/miniapp.py), [telegram_app.py](../telegram_app.py), [telegram_web/index.html](../telegram_web/index.html), [telegram_web/assets/unified-tours.js](../telegram_web/assets/unified-tours.js), [docs/UNIFIED_TOURS_UI_PREVIEW.md](../docs/UNIFIED_TOURS_UI_PREVIEW.md).

Verification / supporting evidence: [tests/test_telegram_tours.py](../tests/test_telegram_tours.py), [tests/test_travel_catalog.py](../tests/test_travel_catalog.py), [tests/test_unified_tours_ui.py](../tests/test_unified_tours_ui.py), [scripts/check_telegram_tours_ui.py](../scripts/check_telegram_tours_ui.py), [scripts/check_telegram_tours_public.py](../scripts/check_telegram_tours_public.py), [scripts/check_telegram_tour_empty_fields.py](../scripts/check_telegram_tour_empty_fields.py), [scripts/check_unified_tours_ui.py](../scripts/check_unified_tours_ui.py), [boot regressions](../tests/test_boot_loading.py), [signed-launch regressions](../tests/test_telegram_launch_hash_ui.py), [real SDK signed-launch check](../scripts/check_telegram_launch_hash_ui.py).

### deployment-operations

Implementation / policy: [telegram_bot.py](../telegram_bot.py), [telegram_tunnel.py](../telegram_tunnel.py), [scripts/deploy_telegram.py](../scripts/deploy_telegram.py), [scripts/deploy_telegram_tours.py](../scripts/deploy_telegram_tours.py), [scripts/refresh_telegram_tours.py](../scripts/refresh_telegram_tours.py).

Verification / supporting evidence: [tests/test_telegram_app.py](../tests/test_telegram_app.py), [docs/TELEGRAM_MINIAPP.md](../docs/TELEGRAM_MINIAPP.md).

### openspec-workflow

Implementation / policy: [AGENTS.md](../AGENTS.md), [openspec/config.yaml](../openspec/config.yaml), [docs/OPENSPEC_WORKFLOW.md](../docs/OPENSPEC_WORKFLOW.md).

Verification / supporting evidence: [openspec/README.md](../openspec/README.md).

## Existing usage and protocol documents

- [Neshan and agency usage](../docs/OPERATOR_GUIDE.md)
- [Google Maps and ranking](../docs/GOOGLE_MAPS.md)
- [Global geography](../docs/GLOBAL_GEOGRAPHY.md)
- [Neshan protocol audit](../docs/PROTOCOL_AUDIT.md)
- [Google protocol audit](../docs/GOOGLE_PROTOCOL_AUDIT.md)
- [Google health audit](../docs/GOOGLE_HEALTH_AUDIT.md)
- [Telegram Mini App and deployment](../docs/TELEGRAM_MINIAPP.md)

## Verification commands

```bash
openspec list --specs
openspec validate --specs --strict --no-interactive
.venv/bin/python -m unittest discover -s tests -v
```

Required live verification must be scoped and reported separately. Current offer counts, saved result counts, tunnel URLs and deployment uptime are operational observations, not permanent requirements.

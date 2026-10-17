---
name: agc
description: "Apply Neshan's shared agency-crawler rules. Route new providers to agc-init, registered providers' unified Tours integration or app-data debugging to agc-front, and source crawler debugging to the shared workflow."
---

# AGC — Agency Crawlers

Build an agency provider that fits the project's common tour catalog, derives its source behavior from direct observation, and runs with bounded CPU/memory use. When asked to implement, continue from planning through implementation and required verification.

## Route the request

- For a new agency/provider, use the [$agc-init subskill](../agc-init/SKILL.md). Read its focused workflow and apply the shared rules here throughout the work; skill composition does not require a separate agent.
- Once a registered provider emits validated bundles and should appear in the shared Tours app, use [$agc-front](../agc-front/SKILL.md). Use it directly to debug an integrated agency's app data. It handles the offer projection, common UI and deploy handoff without per-agency frontend code.
- For an existing provider's source collection or normalization debugging, use the shared workflow below and the relevant existing OpenSpec change. Preserve its evidenced contracts and add regressions for the actual defect/change.

## Establish project context

Run commands from the Neshan repository root. Resolve this skill's real filesystem location when loaded through a discovery symlink; the maintained folder is `.codex/skills/agc/`, three directory levels below the root. If working in another Neshan checkout, use that checkout's current instructions and source contracts.

Read [AGENTS.md](../../../AGENTS.md), the [OpenSpec workflow](../../../docs/OPENSPEC_WORKFLOW.md), the [capability index](../../../openspec/README.md) and any related active change. Read the [agency framework](../../../openspec/specs/agency-framework/spec.md), [crawler audits](../../../openspec/specs/crawler-audits/spec.md), [browser session](../../../openspec/specs/browser-session/spec.md) and [tour normalization](../../../openspec/specs/tour-normalization/spec.md) contracts. Read availability/catalog specs when integrating offers or catalog behavior. These files remain authoritative when policy evolves.

Identify the agency slug, source origin, requested product scope and collection limits. Ask for missing source/scope information only when it affects the implementation; continue independent repository investigation while awaiting it. Preserve unrelated edits and existing agency implementations.

For a proposed provider, use the [agency source quality gate](../../../docs/AGENCY_SOURCE_QUALITY.md) before registration. Audit representative active listing/detail/schedule/price/booking templates, count supported and unsupported records, and restrict or decline scope when source-owned route, travel timing, transport, applicable accommodation, coherent price or current-offer evidence is missing. A useful archive is not automatically a suitable Tours provider.

Before editing implementation, create a named OpenSpec change or update the matching active change. Follow installed `status`/`instructions` dependencies to write proposal, full relevant deltas, design and numbered tasks. Capture initial investigation plans, then update artifacts with observed findings before dependent implementation. Read-only investigation may precede the change. Follow the guide's preservation-delta procedure for work that changes no contract.

## Observe the actual agency website

Always use Playwright attached to the existing operator Chrome with the known project profile through its configured loopback CDP port, default `http://127.0.0.1:9339`, for new agency implementation and debugging. Reuse [CDP validation](../../../travel_crawlers/core/browser.py) and the shared `BrowserLane` in [neshan_transport.py](../../../neshan_transport.py). Respect existing pacing and operator work; create only the minimum owned pages in the attached session.

Park any Chrome window you open tiny at the lower-left immediately after creation, using the project's `~/.claude/tools/cdp_small_window.py` helper when available or equivalent `Browser.setWindowBounds` calls. Set the page's test viewport separately; never move or resize operator-owned windows.

Inspect representative relevant rendered states and DOM, listing/detail relationships, filters, pagination or expansion, and network traffic/internal APIs used by the site. Establish the source's request/response semantics, currencies, dates, source identifiers, termination conditions, errors and any session dependencies. Inspect static HTML/scripts where useful, but compare interpretations with actual observed website behavior. Use bounded read-only request probes to establish whether the observed HTTP/API path works for recurring collection; one successful sample does not prove complete site coverage.

For onboarding or discovery coverage changes, apply [agc-init's mandatory seed and sitemap investigation](../agc-init/SKILL.md#define-and-investigate-the-new-source): check the default sitemap and robots declarations, account for the complete discovered sitemap graph with resumable bounds, and reconcile its tour candidates with primary listings. Keep sitemap coverage, detail review and positive current-offer qualification separate.

Read visible prose, headings, lists, daily programs and footnotes as source evidence, even when no table or JSON labels the facts. Map authored section and offer ownership, original wording, order, alternatives, included/optional costs and conflicts. The developer LLM must actively interpret these claims, record field ownership and candidate decisions, and distinguish missing source evidence from missing normalization rules or unreviewed coverage. Apply the [agc-init semantic review procedure](../agc-init/SKILL.md#developer-llm-semantic-review-is-mandatory), including for debugging. Convert explicit claims into source-scoped deterministic parsing and fixtures; leave unsupported values unknown. Do not use a routine LLM call as a substitute for a tested recurring parser.

Inspect explicit top facts and day-one departure/movement clauses before marking an origin or ordered stop unknown. Tie review decisions to the owning phrase and field, not a whole-program hash: unrelated copy edits must not discard independently evidenced facts. Reserve manual review for genuine ambiguity or contradiction; distinguish visits from optional excursions and mere connections.

Record dated, scoped, sanitized evidence and failures/limits in the change's verification record, with captures under the agency's private archive or diagnostic paths. Whitelist public semantic facts and use [shared sanitization](../../../travel_crawlers/core/serialization.py); omit credentials, cookies, authorization headers, private browser identity and opaque session/tracking identifiers from retained evidence and fixtures. Keep published package facts and date/party-specific inventory observations distinct.

If the known session is unavailable or the shared lane is occupied, report the required observation as pending. Continue independent planning/fixtures where useful, but keep the affected change active. Do not start a substitute profile, restart Chrome or claim fixture checks replace required live observation. Close owned pages/listeners and detach the client while preserving the browser and pre-existing tabs. Report source challenges for operator action under the browser-session contract.

## Choose efficient recurring collection

Prefer verified direct HTTP/API requests and parsing where they supply the required source facts correctly. Reuse pooled asynchronous connections; respect source scope/robots, shared pacing, budgets, timeouts and bounded retries/backoff. Confirm pagination and completeness through observed source contracts, not guessed page numbers or endpoints.

When an operation demonstrably needs browser state or rendering, record that reason and use the smallest necessary attached-browser operation. Selenium and full-page/headful automation are not the default crawler architecture. Existing Google/Neshan browser contracts stay unchanged. An API seen in Chrome is not assumed to work anonymously or with fabricated session parameters.

Make CPU/memory limits part of the OpenSpec design: bound concurrency, queued tasks, open tabs, in-memory response retention, request/pagination budgets, retries and timeouts. Stream or batch observations, persist incrementally and reuse valid cache/checkpoints. Preserve resumability and raw evidence without loading entire archives into memory or repeatedly scanning unchanged data. Choose workload-specific bounds and record their rationale rather than inventing universal performance thresholds.

An archive-normalize command must make zero network requests, including under force flags. If retained raw evidence lacks a required source block, report `recapture_required` and collect only the affected URLs in a separate, explicitly bounded operation; test the offline contract. Follow [agc-init's capture/repair procedure](../agc-init/SKILL.md#design-transport-and-resource-lifecycles) for deciding between re-normalization and selective recapture.

## Implement the common provider contract

Read [BaseTravelCrawler](../../../travel_crawlers/base.py), the current [domain models](../../../travel_crawlers/domain.py), [registry](../../../travel_crawlers/registry.py) and [registration models](../../../travel_crawlers/models.py). Use [Tahagasht's provider](../../../travel_crawlers/agencies/tahagasht/provider.py) and [adapter](../../../travel_crawlers/agencies/tahagasht/adapter.py) as integration examples, not as assumptions about another site's selectors or APIs.

Create source-specific implementation under `travel_crawlers/agencies/<agency_slug>/`. Every provider must inherit `BaseTravelCrawler` and supply:

| Component | Required result |
| --- | --- |
| `agency` | Stable `AgencyIdentity`; access starts no collection. |
| `capabilities` | Honest `CrawlerCapabilities`; supported features do not guarantee every value exists. |
| `discover_tours(scope)` | Agency-scoped `AsyncIterator[TourReference]` with truthful discovery coverage. |
| `collect_tour(reference)` | Matching `RawTourObservation` retaining source facts and unmapped public fields. |
| `normalize_tour(observation)` | Source-evidenced, validated `NormalizedTourBundle` under the common domain contract. |

Keep shared `crawl`, validation, events and normalization checkpoint orchestration in the base class. Register `AgencySpec` with a `crawler_factory` through `travel_crawlers/registry.py`; expose only supported commands as `main(argv=None)`. Imports/help/identity reads must not start browser or database collection.

Override `refresh`, `coverage` or `quote` only as supported by observed source behavior; keep unsupported live refresh/quotation explicit. Scope collection to the agency and keep its raw archive separate from provider checkpoints and the normalized catalog, using [agency data paths](../../../travel_crawlers/core/paths.py). Version changed normalization semantics so unchanged captures can be reprocessed correctly.

Preserve exact source locations/aliases, every evidenced itinerary stay in order, alternative origins, original calendar/date precision, decimal money and currencies, zero versus unknown, and field evidence. Do not infer missing years, stops, rates or inventory from titles or a bounded empty search. Current offers require fresh positive evidence under the applicable availability contract.

For current publication, document and test an agency-specific positive classifier, freshness interval and negative overrides. A live listing must connect to an enabled source booking path and future fixed or verified flexible timing, or another independently observed current signal. A site-declared registration channel plus the tour's own enabled CTA and fresh positive product facts can qualify with a needs-confirmation status; a generic contact link alone cannot. Evaluate every rejection reason on that tour's evidence, not on its domestic/international family. Exclude sold-out/cancelled/disabled and all-past choices, keep failed/unknown checks noncurrent, and retain archived evidence with reasons. Produce a captured → past → sold out → listed future → current funnel and investigate any single reason that blocks most viable candidates. A published offer does not confirm inventory.

Establish a per-person charge basis only from an explicit source label or evidenced commerce semantics such as person capacity together with per-unit quantity pricing. If the basis is unstated, retain an indicative, noncomparable price when the other qualifying facts hold; keep separately charged or estimated extras distinct from the base rate.

## Verify and finish

Use `.venv/bin/python` for project checks. Select existing relevant tests and add source fixtures/regressions for the new behavior: ABC/registry identity, scope, extraction, pagination completion, unknown fields, same-bundle associations, source evidence and checkpoint retry/resume. The shared starting points are [crawler tests](../../../tests/test_travel_crawlers.py) and [catalog tests](../../../tests/test_travel_catalog.py). Expand testing only for unresolved concerns or project-required checks.

Compare collector/normalized output with scoped independent CDP observations across the relevant source templates and error cases. Use diagnostic checkpoints; preserve customer archives and active jobs. Record the representative workload, request count, concurrency, elapsed time, available peak-memory/CPU observations, resource bounds, failures and measurement limitations. Missing measurements are limitations, never passed checks or guarantees; a bounded run is not exhaustive.

Update artifacts when discoveries change the design; check tasks only after completion. Record actual commands/results in `verification.md`, pass strict change validation, and use normal validated archive to synchronize completed deltas. Validate canonical specs afterward. Required observation or implementation checks still pending keep the change active.

Report the delivered provider/integration, chosen transport and any evidenced browser fallback, test/live scope, resource observations, limitations and OpenSpec change/archive path. Deployment, publication and booking/payment require their own explicit scope; development does not authorize them.

When handing short-lived current offers to [$agc-front](../agc-front/SKILL.md), include a bounded recurring refresh of the reviewed cohort, separate from new-tour discovery and with independent agency failure status. After an authorized publication, verify the first scheduled refresh result and eligible count; a one-time import or preview does not establish sustained availability.

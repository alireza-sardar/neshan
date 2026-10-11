---
name: agc-init
description: "Develop and integrate a new travel agency crawler in the Neshan project. Use when adding a previously unsupported agency/provider; read the parent agc skill for mandatory ABC, Playwright/CDP observation and efficiency rules."
---

# AGC Init — New Agency Crawler

Read the parent [$agc skill](../agc/SKILL.md) first. It owns the common project context, mandatory shared ABC, known-profile Playwright/CDP investigation, efficient transport/resource rules and completion criteria. Apply those rules throughout this workflow; do not duplicate them into a separate framework or infer permission for deployment/booking.

## Define and investigate the new source

Establish the agency slug, origin, requested tour/product coverage and budgets. Inspect current registration to confirm whether this is a new provider; route an existing provider's debugging/extension to `$agc`. Ask only for missing source/scope details that affect implementation and continue independent repository preparation.

Create a named OpenSpec change before implementation using the current repository instructions and installed artifact dependency order. Identify existing capabilities affected, provider scope, archive paths, transport investigation and verification needs. Keep missing live evidence explicitly pending.

Use the parent's required attached Playwright/CDP strategy to observe representative listing/detail templates, filters, pagination/expansion and website traffic/internal APIs. Map each requested field to its actual source and note absent fields, alternative templates, session dependencies and errors. Compare rendered facts and observed response payloads; do not reuse another agency's selectors/API assumptions.

Probe a bounded read-only HTTP/API path where appropriate to establish efficient collection feasibility. Record the observed inputs, pagination/termination semantics, date/currency interpretation and failures in sanitized evidence. Update the design/specs/tasks with findings before dependent implementation, including any necessary browser fallback and CPU/memory/work bounds.

## Build and integrate the provider

Create `travel_crawlers/agencies/<agency_slug>/` with source-specific parsing, scope and persistence. Reuse shared core paths, CDP validation, pacing and sanitization. Keep the agency raw archive, provider checkpoints and shared normalized catalog separate; preserve complete raw public evidence incrementally without unbounded memory retention.

Implement a `BaseTravelCrawler` subclass with `agency`, `capabilities`, `discover_tours`, `collect_tour` and `normalize_tour`, using the current shared domain models and base orchestration. Return matching raw observations and validated normalized bundles. Advertise only supported capabilities; retain unknowns, unmapped facts and source provenance. Apply the parent's exact-location, itinerary/date/money and current-offer rules.

Add `AgencySpec`/supported `CommandSpec` registrations and `crawler_factory` through the shared registry. Imports, identity access and command help must remain free of collection work. Implement live refresh or quotation only when observed support exists; unsupported features stay explicit. Choose a normalizer version and retain checkpoint retry/resume behavior.

Prefer the verified pooled HTTP/API transport, bounded tasks/queues/retries and streaming/batched persistence. Any required attached-browser work must retain its observed rationale, smallest feasible scope and owned-resource cleanup. Avoid inventing a source API, total count, booking inventory or completed coverage.

## Establish acceptance and finish

Add source-specific fixtures and meaningful regressions for discovered templates, scope, pagination, currencies/dates/unknowns, source associations and partial/error handling. Verify shared ABC/registry identity, command help and independent checkpoint resume/retry. Use `.venv/bin/python` and select relevant existing checks before broadening.

Compare output with independent scoped CDP observations. Record the representative workload, request count, concurrency, elapsed time, available peak-memory/CPU observations and measurement limitations, following the parent's resource requirements. An unavailable/busy operator session leaves the required live check pending and the OpenSpec change active; fixture success alone does not complete the new provider.

Record actual results, complete only verified tasks, pass strict change validation and perform normal validated archive/canonical validation when all required work is complete. Report the new agency and commands, supported/unsupported capabilities, chosen transport/fallback, evidence/test/resource scope, limitations and OpenSpec path. Finish the requested implementation rather than stopping at a proposal when implementation is authorized.

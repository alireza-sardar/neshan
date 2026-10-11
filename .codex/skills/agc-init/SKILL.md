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

## Design transport and resource lifecycles

Use the [Tahagasht HTTP refactor and measurements](../../../docs/TAHAGASHT_LIVE_QUOTES_AND_EFFICIENCY.md) as an implementation example. Choose this agency's budgets from its observed payloads, pacing and workload; Tahagasht's endpoints, numeric limits and inventory semantics are not defaults for another source.

- **Connections and payloads:** Reuse one pooled asynchronous client per crawl or service lifecycle, with explicit ownership and shutdown cleanup. Create it lazily when idle access needs no collection. Enforce response byte limits while streaming, before retaining or parsing the complete body; also bound decoded HTML/JSON complexity where needed. Validate source scope and redirects, per-request timeouts and an overall operation budget. Retry only operations whose observed semantics allow it, with bounded backoff and throttling handling; do not automatically retry a source POST merely because it performs a search.
- **Work admission:** Bound connection count, active workers and pending work separately. Use a persisted frontier or bounded producer/worker queue instead of creating a task for every discovered URL. Keep request, origin/filter and pagination budgets explicit. Inspect whether pagination fetches more data or merely reveals already-loaded cards before adding requests.
- **Parsing and checkpoints:** Where verified HTML/API facts suffice, capture and sanitize source evidence once, then extract/normalize offline without reopening Chrome or refetching unchanged pages. Stream database discovery and process bounded batches; retain source checksums and parser/normalizer versions for selective reprocessing. Persist completed units incrementally, leave budget-interrupted work resumable, and stage a successful discovery refresh before replacing membership. Failed requests or unexpected markup must remain failed/pending rather than become a successful empty listing.

For requested, source-supported live quotes, collect on demand for explicit dates/travelers and selected choices rather than sweeping every date, hotel and room combination. Validate constraints before upstream work. Bound independent jobs and compact result sizes; coalesce identical requests without letting one cancelled waiter destroy other waiters' work. Include source configuration and selection inputs in cache identity, preserve observation time on hits, and remove expired entries during idle time as well as on access. Keep transient source contexts/booking payloads out of archives and public results; bound any persisted observations separately. Close only owned clients/tasks/pages. Document residual idle pool/cache/catalog memory instead of promising zero idle RAM or CPU.

## Build and integrate the provider

Create `travel_crawlers/agencies/<agency_slug>/` with source-specific parsing, scope and persistence. Reuse shared core paths, CDP validation, pacing and sanitization. Keep the agency raw archive, provider checkpoints and shared normalized catalog separate; preserve complete raw public evidence incrementally without unbounded memory retention.

Implement a `BaseTravelCrawler` subclass with `agency`, `capabilities`, `discover_tours`, `collect_tour` and `normalize_tour`, using the current shared domain models and base orchestration. Return matching raw observations and validated normalized bundles. Advertise only supported capabilities; retain unknowns, unmapped facts and source provenance. Apply the parent's exact-location, itinerary/date/money and current-offer rules.

Add `AgencySpec`/supported `CommandSpec` registrations and `crawler_factory` through the shared registry. Imports, identity access and command help must remain free of collection work. Implement live refresh or quotation only when observed support exists; unsupported features stay explicit. Choose a normalizer version and retain checkpoint retry/resume behavior.

Implement the resource decisions above alongside the provider contract. Any required attached-browser work must retain its observed rationale, smallest feasible scope and owned-resource cleanup. Avoid inventing a source API, total count, booking inventory or completed coverage.

## Establish acceptance and finish

Add source-specific fixtures and meaningful regressions for discovered templates, scope, pagination, currencies/dates/unknowns, source associations and partial/error handling. Verify shared ABC/registry identity, command help and independent checkpoint resume/retry. Use `.venv/bin/python` and select relevant existing checks before broadening.

Compare public semantic facts from the HTTP/offline parser with independent scoped CDP observations across relevant templates and empty/error states, including entity associations, prices and calendars. Explain benign URL serialization/sanitization differences without hiding missing facts. Exercise a budget cutoff and resume, schema drift, and lifecycle cleanup; for live quotes, verify admission, duplicate coalescing, cancellation and idle expiry where implemented.

Record the representative workload, upstream request/response-byte counts, actual concurrency, elapsed time, process CPU and available peak memory. Identify the measurement method and whether shared Chrome or the whole service is included. If inherited `getrusage` high-water marks are unrelated to the measured process, use a reliable process measurement such as Linux `/proc/self/status` VmHWM or report the limitation. Distinguish per-request payload limits from peak memory after parsing/concurrent work, and active-work peaks from idle retention. Do not present one workload as a universal limit or bounded choices as exhaustive inventory. An unavailable/busy operator session leaves the required live check pending and the OpenSpec change active; fixture success alone does not complete the new provider.

Record actual results, complete only verified tasks, pass strict change validation and perform normal validated archive/canonical validation when all required work is complete. Report the new agency and commands, supported/unsupported capabilities, chosen transport/fallback, evidence/test/resource scope, limitations and OpenSpec path. Finish the requested implementation rather than stopping at a proposal when implementation is authorized.

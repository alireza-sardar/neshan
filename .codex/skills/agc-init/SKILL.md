---
name: agc-init
description: "Develop and integrate a new travel agency crawler in the Neshan project. Use when adding a previously unsupported agency/provider; read the parent agc skill for mandatory ABC, Playwright/CDP observation and efficiency rules."
---

# AGC Init — New Agency Crawler

Read the parent [$agc skill](../agc/SKILL.md) first. It owns the common project context, mandatory shared ABC, known-profile Playwright/CDP investigation, efficient transport/resource rules and completion criteria. Apply those rules throughout this workflow; do not duplicate them into a separate framework or infer permission for deployment/booking.

## Define and investigate the new source

Establish the agency slug, origin, requested tour/product coverage and budgets. Inspect current registration to confirm whether this is a new provider; route an existing provider's debugging/extension to `$agc`. Ask only for missing source/scope details that affect implementation and continue independent repository preparation.

Apply the [agency source quality checklist](../../../docs/AGENCY_SOURCE_QUALITY.md) before accepting a new provider. Sample every relevant active template and record supported/unknown/conflicting facts and counts for route and origin, timing, transport, overnight accommodation, coherent price and fresh booking evidence. If a template fails the mandatory Tours gate, restrict that scope or decline the source; retain useful historical observations separately. Do not register the provider based on a rich itinerary alone.

Create a named OpenSpec change before implementation using the current repository instructions and installed artifact dependency order. Identify existing capabilities affected, provider scope, archive paths, transport investigation and verification needs. Keep missing live evidence explicitly pending.

Use the parent's required attached Playwright/CDP strategy to observe representative listing/detail templates, filters, pagination/expansion and website traffic/internal APIs. Map each requested field to its actual source and note absent fields, alternative templates, session dependencies and errors. Compare rendered facts and observed response payloads; do not reuse another agency's selectors/API assumptions.

Probe a bounded read-only HTTP/API path where appropriate to establish efficient collection feasibility. Record the observed inputs, pagination/termination semantics, date/currency interpretation and failures in sanitized evidence. Update the design/specs/tasks with findings before dependent implementation, including any necessary browser fallback and CPU/memory/work bounds.

## Preserve relationships when digesting DOM

Apply this to parsing HTTP HTML and rendered DOM. Before flattening fields, map which source elements own each entity, value and relationship; record those boundaries and expected cardinalities in the design.

- **Extract within meaningful source groups:** Identify the card, table row, section or explicitly linked panel that establishes ownership. Scope field selectors to that group and its member blocks. Account for shared headings, table headers, `rowspan`/`colspan` and explicit tab/panel references where they establish scope; a nearby element or arbitrary closest `div` is not sufficient evidence.
- **Retain shared and individual facts:** When source structure and labels establish that several hotels share one combination's rate table, preserve every member and its own city, stars, meals and stated nights, then associate those rates with the complete combination. Distinguish simultaneous components from alternative choices using source structure and labels; do not copy one member's facts to the others.
- **Capture relationships before normalization:** Keep source group/member identities, parent references, member order and field provenance in raw observations. Prefer published IDs; otherwise scope structural ordinals to the source URL and capture/version. Preserve those associations through normalization, database writes, exports and app display. A capture ordinal is not a permanent cross-refresh identity.
- **Keep repeated labels distinct:** The same hotel, room or date label may occur in different groups with different companions, prices or conditions. Bind values using evidenced structural ownership or explicit source references. Do not join page-wide arrays by position, hotel-name matching alone or fuzzy text similarity when those would discard group context.
- **Preserve order without inventing chronology:** Retain evidenced member order and distinguish alternatives from ordered components. DOM display order establishes itinerary travel order only when source itinerary/sequence evidence supports it.
- **Keep unresolved relationships explicit:** If markup changes, a member is missing or ownership is ambiguous, retain the source facts and report the association as unknown/partial. Do not attach a rate to the first hotel, borrow a neighboring date/price or fill member-specific fields from a global value without source evidence.
- **Read narrative text as structure:** The developer agent must inspect rendered section headings, bullet lists, numbered day programs and footnotes when no table/API defines the tour. Identify explicit stay/night/hotel/star, travel leg/mode, service inclusion, date and price claims with source group/text provenance. Distinguish a page update from departure, substitutions from guaranteed hotels and conflicting airfare statements from a settled inclusion rule. Implement repeatable bounded extraction and test its unknown/conflict cases; routine production collection does not depend on per-page LLM inference.

For example, two cards sharing the same Phuket hotel but naming different Pattaya hotels must remain two complete hotel combinations, each with its own traveler rates. Use the [verified Tahagasht association defect](../../../openspec/changes/archive/2026-10-11-fix-tahagasht-hotel-rate-associations/verification.md) as the motivating example, not as another agency's selector contract.

## Design transport and resource lifecycles

Use the [Tahagasht HTTP refactor and measurements](../../../docs/TAHAGASHT_LIVE_QUOTES_AND_EFFICIENCY.md) as an implementation example. Choose this agency's budgets from its observed payloads, pacing and workload; Tahagasht's endpoints, numeric limits and inventory semantics are not defaults for another source.

- **Connections and payloads:** Reuse one pooled asynchronous client per crawl or service lifecycle, with explicit ownership and shutdown cleanup. Create it lazily when idle access needs no collection. Enforce response byte limits while streaming, before retaining or parsing the complete body; also bound decoded HTML/JSON complexity where needed. Validate source scope and redirects, per-request timeouts and an overall operation budget. Retry only operations whose observed semantics allow it, with bounded backoff and throttling handling; do not automatically retry a source POST merely because it performs a search.
- **Work admission:** Bound connection count, active workers and pending work separately. Use a persisted frontier or bounded producer/worker queue instead of creating a task for every discovered URL. Keep request, origin/filter and pagination budgets explicit. Inspect whether pagination fetches more data or merely reveals already-loaded cards before adding requests.
- **Parsing and checkpoints:** Where verified HTML/API facts suffice, capture and sanitize source evidence once, then extract/normalize offline without reopening Chrome or refetching unchanged pages. Stream database discovery and process bounded batches; retain source checksums and parser/normalizer versions for selective reprocessing. Persist completed units incrementally, leave budget-interrupted work resumable, and stage a successful discovery refresh before replacing membership. Failed requests or unexpected markup must remain failed/pending rather than become a successful empty listing.

For requested, source-supported live quotes, collect on demand for explicit dates/travelers and selected choices rather than sweeping every date, hotel and room combination. Validate constraints before upstream work. Bound independent jobs and compact result sizes; coalesce identical requests without letting one cancelled waiter destroy other waiters' work. Include source configuration and selection inputs in cache identity, preserve observation time on hits, and remove expired entries during idle time as well as on access. Keep transient source contexts/booking payloads out of archives and public results; bound any persisted observations separately. Close only owned clients/tasks/pages. Document residual idle pool/cache/catalog memory instead of promising zero idle RAM or CPU.

## Build and integrate the provider

Create `travel_crawlers/agencies/<agency_slug>/` with source-specific parsing, scope and persistence. Reuse shared core paths, CDP validation, pacing and sanitization. Keep the agency raw archive, provider checkpoints and shared normalized catalog separate; preserve complete raw public evidence incrementally without unbounded memory retention.

Implement a `BaseTravelCrawler` subclass with `agency`, `capabilities`, `discover_tours`, `collect_tour` and `normalize_tour`, using the current shared domain models and base orchestration. Return matching raw observations and validated normalized bundles. Advertise only supported capabilities; retain unknowns, unmapped facts and source provenance. Apply the parent's exact-location, itinerary/date/money and current-offer rules.

Build a source-specific current-offer classifier before admitting records to the current catalog. Link a fresh positive primary listing to the same offer's future fixed date or verified flexible booking control and enabled relevant booking path (or an equivalent independently verified source signal). Apply sold-out/cancelled/disabled/all-past overrides. Failed, stale and ambiguous checks stay noncurrent; keep raw historical/rejected records with reasons. Skip routine detail refresh for listing-proven rejects when safe, without deleting prior captures or treating an empty upcoming-filter result as a universal negative.

Add `AgencySpec`/supported `CommandSpec` registrations and `crawler_factory` through the shared registry. Imports, identity access and command help must remain free of collection work. Implement live refresh or quotation only when observed support exists; unsupported features stay explicit. Choose a normalizer version and retain checkpoint retry/resume behavior.

Implement the resource decisions above alongside the provider contract. Any required attached-browser work must retain its observed rationale, smallest feasible scope and owned-resource cleanup. Avoid inventing a source API, total count, booking inventory or completed coverage.

## Establish acceptance and finish

Add source-specific fixtures and meaningful regressions for discovered templates, scope, pagination, currencies/dates/unknowns, source associations and partial/error handling. Verify shared ABC/registry identity, command help and independent checkpoint resume/retry. Use `.venv/bin/python` and select relevant existing checks before broadening.

Compare public semantic facts from the HTTP/offline parser with independent scoped CDP observations across relevant templates and empty/error states, including entity associations, prices and calendars. Explain benign URL serialization/sanitization differences without hiding missing facts. Exercise a budget cutoff and resume, schema drift, and lifecycle cleanup; for live quotes, verify admission, duplicate coalescing, cancellation and idle expiry where implemented.

For DOM-based collection, verify complete group membership, cardinality, source order and value ownership through the persisted normalized output and any affected app/export view. Include meaningful fixtures for shared multi-member rates, repeated labels in different groups, relevant header/span/panel scope and incomplete or ambiguous groups; assert the correct associations and explicit unknowns, not only extracted text or total counts.

Record the representative workload, upstream request/response-byte counts, actual concurrency, elapsed time, process CPU and available peak memory. Identify the measurement method and whether shared Chrome or the whole service is included. If inherited `getrusage` high-water marks are unrelated to the measured process, use a reliable process measurement such as Linux `/proc/self/status` VmHWM or report the limitation. Distinguish per-request payload limits from peak memory after parsing/concurrent work, and active-work peaks from idle retention. Do not present one workload as a universal limit or bounded choices as exhaustive inventory. An unavailable/busy operator session leaves the required live check pending and the OpenSpec change active; fixture success alone does not complete the new provider.

Record actual results, complete only verified tasks, pass strict change validation and perform normal validated archive/canonical validation when all required work is complete. Report the new agency and commands, supported/unsupported capabilities, chosen transport/fallback, evidence/test/resource scope, limitations and OpenSpec path. Finish the requested implementation rather than stopping at a proposal when implementation is authorized.

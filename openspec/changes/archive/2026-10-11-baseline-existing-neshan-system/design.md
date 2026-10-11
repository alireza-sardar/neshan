## Context

The project is Python >=3.10 with Playwright CDP, aiohttp, SQLite, Pydantic and jdatetime. It attaches to an existing loopback Chrome session. Neshan uses a captured same-origin request contract; Google follows UI actions and observes structured responses. Their checkpoint namespaces are separate, while their browser lane is shared. Tour providers retain private raw archives and produce a separate normalized catalog. Telegram exposes restricted authenticated views.

This migration records the implementation present on 2026-10-11. Existing usage documents and test fixtures are evidence; dated live audit results are observations with their original limitations. No source-wide completeness, live package inventory or licensed production operation is inferred from successful tests.

## Goals / Non-Goals

**Goals:** Establish capability specs for every existing functional area, trace them to source/tests, preserve the recent availability and ordered-route requirements, and make future artifact maintenance mandatory. Complete this initial adoption through validation, synchronization and archival.

**Non-Goals:** Reimplement prior features, fabricate separate historical proposals, change runtime contracts or dependencies, refresh customer data, reset quotas, restart services, upgrade the global OpenSpec install or change the operator browser.

## Decisions

### Retrospective baseline in one adoption change

Use 25 cohesive capability files and one initial `ADDED Requirements` migration because canonical specs are empty. The proposal identifies existing behavior separately from the new governance policy. Future behavior edits use full `MODIFIED` blocks against canonical specs. An invented change per historical feature would misrepresent dates, intent and verification; direct untracked canonical writes would lose the adoption workflow.

### Keep behavior and implementation evidence separate

Specs describe observable input/output, failure, resume and exclusion rules. The capability index maps files and tests; this design records module architecture. Config stays concise and points to the index instead of injecting all specs on every request. Dynamic counts such as current tour inventory and saved Maps result totals belong in dated evidence, never permanent requirements.

```mermaid
flowchart TD
  Chrome[Operator Chrome] --> N[Neshan discovery and enrichment]
  Chrome --> G[Google UI discovery and enrichment]
  N --> NS[Neshan checkpoints and API]
  G --> GS[Google checkpoints and API]
  GS --> R[Explained ranking]
  R --> J[Telegram private jobs and saved results]
  Chrome --> A[Agency scoped collection]
  A --> Raw[Versioned agency archive]
  Raw --> Normalize[Provider normalization and evidence]
  Normalize --> Catalog[Shared validated tour catalog]
  Catalog --> Query[Local agent search and party pricing]
  Catalog --> Current[Fresh positive availability gate]
  Current --> Tours[Telegram tour filters and ordered routes]
  Auth[Telegram identity and session] --> J
  Auth --> Tours
```

### Use installed workflow authority

The installed CLI is 1.4.1 with five Codex skills in `.codex/skills`. The upstream manuals snapshot is commit `9111a7654d7800391459431fff4eaf66e33a3d2e`. Upstream now documents additional commands and `.agents/skills`; retain the installation already selected by the owner and query `status`/`instructions`/`--help` for actual compatibility. Keep the default `spec-driven` schema. A custom schema or external store is unnecessary for one repo.

### Durable repository policy

Put the owner-requested rule in root `AGENTS.md`, outside generated OpenSpec marker blocks, and reinforce it through project context and artifact rules. Every change requires a named active change with proposal, appropriate specs, design and tasks before implementation. Pure refactors/documentation changes keep the workflow and explicitly document preserved behavior; do not invent new behavior to satisfy a delta parser. Use installed-version support for no-behavior-change metadata only after checking it. Keep concise artifacts for small edits.

### Availability uses positive published evidence

`availability.py`, category traversal in `tours.py`, provider normalization, catalog and Mini App gating form one chain. Capture unfiltered main-list cards across all exact origin options before the checked filter replaces them. The native request uses `upcomingTours=on`; qualified future schedules/flexible booking/individual packages survive its empty response. Sold-out or past fixed departures remain excluded. Main-list emptiness is distinct from missing markup or failed/incomplete audits. A current app record requires positive evidence checked within 24 hours; raw historical archives remain private. Final agency inventory still requires confirmation.

### Exact routes are source based

Normalize source city/airport metadata and explicit nights/city clauses in order. Preserve distinct origins as alternatives. Connecting flights do not create itinerary stops; return destinations need explicit inbound evidence. The RTL UI renders the complete ordered route with arrows. Hotel city sets without source order remain unordered. Mini App location filters require equality against source names/codes/aliases; the internal catalog's broader text matching remains a separate existing interface.

## Risks / Trade-offs

- Existing private web layouts can change → retain observable failure/unknown rules and link protocol audits; do not promise selector permanence.
- Specs can overstate implementation → anchor requirements to source/test evidence and retain limitations in each relevant capability.
- Documentation baseline is large → organize by capability and provide a source/test index and workflow entry point.
- OpenSpec structure checks cannot enforce every code edit → root agent instructions make the rule durable; validation verifies artifact structure, not semantic implementation. No CI or Git hook is claimed where none exists.
- Upstream and installed versions differ → record both, use installed instructions, avoid unsupported flags and generated-file overwrites.

## Migration Plan

1. Read upstream manuals and installed skills; inventory existing interfaces, code and tests.
2. Write proposal, design, all initial capability deltas and adoption tasks in CLI dependency order.
3. Add repository policy, config context/rules and linked workflow/capability documentation.
4. Run strict validation, isolated existing tests and path/coverage checks; record actual outcomes and remaining limitations.
5. Finish tasks, use normal validated CLI archive to synchronize all specs, verify canonical content and active-change state.

Rollback consists of reverting the adoption files to their pre-migration state after preserving any subsequent changes. No runtime data migration or service rollback is needed.

## Open Questions

No unresolved decisions block this adoption. Future provider registrations, a durable tunnel domain and live package quotes require their own changes. The baseline does not claim they already exist.

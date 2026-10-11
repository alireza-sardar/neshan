## Context

`BaseTravelCrawler` already requires agency identity, capabilities, discovery, collection and normalization; the registry checks inheritance/agency identity and the base owns validated, resumable catalog imports. Existing audits attach to the operator's known-profile Chrome at the configured loopback CDP endpoint (default `http://127.0.0.1:9339`). The owner now makes these architecture and observation practices permanent and adds an explicit efficiency principle.

## Goals / Non-Goals

Goals: durable instructions for future agents; evidence-based agency implementation/debugging; consistent catalog integration; efficient transport and bounded memory/CPU use.

Non-goals: changing current crawler code, replacing current browser transports, introducing a framework/dependency, enforcing policy through a new hook, or completing the unrelated ongoing Tahagasht audit.

## Decisions

- Place a dedicated mandatory agency-crawler section in root `AGENTS.md`, outside generated markers. Reinforce it in `openspec/config.yaml` context and planning/verification rules; explain application in `docs/OPENSPEC_WORKFLOW.md` and README onboarding. Do not edit generated skill files. Update the capability index counts after synchronization.
- Explicitly require subclassing the shared ABC, implementing all five abstract components and registering the provider. Retain base orchestration, evidence, schema validation, capability honesty and archive separation. Existing runtime enforcement stays unchanged.
- Always investigate new or debugged agency behavior by attaching Playwright to the existing known-profile Chrome over validated loopback CDP. Observe representative DOM, rendered states, pagination and relevant website traffic/internal APIs. Record sanitized dated scope, parameters/semantics, limits and failures; do not guess APIs/selectors from another agency. Respect the shared lane, operator tabs/profile and session privacy. If the session is unavailable/busy, report the required observation as pending and retain the affected change as active; fixtures do not substitute for required live evidence.
- Separate investigation from recurring collection design. Prefer verified HTTP/API requests and parsing, pooled asynchronous connections, bounded concurrency/timeouts/retries, incremental persistence and small batches/streaming. Use browser work only when observation shows it is necessary, recording its reason, smallest feasible scope and resource bounds. Selenium and full-page/headful automation are not default production transports. Existing Google/Neshan browser requirements remain unchanged, and the policy does not assume every agency API can be replayed anonymously.
- Treat CPU/memory as explicit design and verification concerns. Future new crawler or runtime crawler changes record workload/request count, concurrency, elapsed time, available peak-memory/CPU observations and measurement limitations. Avoid arbitrary universal thresholds; limits follow the workload and operator environment. Bound tabs, payload retention and work queues, avoid repeated full scans, and close only owned resources.
- Verify policy coverage/coherence and preservation of existing scenarios; run existing relevant ABC and registry/CDP fixture tests, strict change validation, normal archive and canonical validation. No live observation or performance benchmark is necessary to publish documentation alone; do not claim current implementations were audited by this change.

## Risks / Trade-offs

Policy lost during integration refresh → root instructions and project-owned context/specs are the durable sources.

An observed API depends on browser state → record the dependency and use the smallest evidenced fallback while protecting private session values.

Busy operator session → defer required live verification honestly rather than starting another profile or disturbing active work.

Efficiency confused with aggressive traffic → retain pacing, source scope, retries/budgets and truthful partial results.

Concurrent Tahagasht edits → touch only policy/docs, this change and its canonical requirements; any local commit stages only these paths.

## Migration / Rollback

No deployment or data migration. Apply these rules to subsequent agency additions/debugging; any future policy revision follows OpenSpec. Documentation can be reverted independently of ongoing runtime work.

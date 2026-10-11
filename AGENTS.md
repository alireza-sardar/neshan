# Project instructions

## Mandatory OpenSpec workflow

The project owner requires OpenSpec for **every new feature and every system change**. Before editing implementation, create a named change under `openspec/changes/` or update the relevant active change. This includes bug fixes, refactors, configuration/dependency changes, schema/data migrations, UI changes and documentation. Read-only investigation does not require a change.

1. Read [the workflow guide](docs/OPENSPEC_WORKFLOW.md), [the capability index](openspec/README.md), relevant canonical specs and any related active change.
2. Create or update `proposal.md`, needed `specs/<capability>/spec.md` deltas, `design.md` and numbered `tasks.md` before dependent implementation. Keep small changes concise. Follow the installed CLI's `status` and `instructions` dependency order.
3. Reuse capability names. For `MODIFIED`, include the **entire requirement and all retained scenarios**. For unchanged behavior, record preserved contracts and verification; do not invent behavior. Follow the guide's installed-version preservation procedure.
4. Update artifacts when intent, requirements or design changes, before dependent work continues. Implement tasks and check them only after completion.
5. Run meaningful verification and strict OpenSpec validation. Record actual results and limitations. Unresolved implementation or required checks stay active.
6. Synchronize completed deltas through normal validated archive, then validate canonical specs. Preserve archived proposal/design/tasks/evidence. Do not bypass validation or silently skip synchronization for behavioral work.

This is permanent repository policy. Keep it outside generated integrations and legacy managed marker blocks so `openspec init`/`update` cannot overwrite it. The config reinforces this rule. Do not upgrade the CLI or regenerate integrations merely to perform a feature change.

## Mandatory agency crawler architecture and investigation

These are permanent owner rules for every subsequent agency crawler implementation and debugging change. Keep them in this root document and OpenSpec project context, outside generated integrations. Read the [agency contract](openspec/specs/agency-framework/spec.md), [audit contract](openspec/specs/crawler-audits/spec.md) and [onboarding instructions](README.md#add-another-agency).

Use the project-owned [$agc skill](.codex/skills/agc/SKILL.md) for agency provider work and its [$agc-init subskill](.codex/skills/agc-init/SKILL.md) when developing a new crawler. They apply these rules; the root policy and canonical contracts remain authoritative.

1. **Shared ABC is mandatory.** Every new agency crawler must inherit `BaseTravelCrawler` from `travel_crawlers/base.py`, implement `agency`, `capabilities`, `discover_tours`, `collect_tour` and `normalize_tour`, and register its provider in the shared registry. Use validated `NormalizedTourBundle` outputs and the base orchestration, validation, events and normalization checkpoints. Keep source-specific selectors, API interpretation and extraction inside the agency package; explicitly report unsupported features and unknown fields.
2. **Always observe the real source through Playwright/CDP.** When implementing a new agency crawler or debugging one, attach Playwright to the existing operator Chrome with the known project profile through its configured loopback CDP port (default `http://127.0.0.1:9339`). Directly inspect relevant DOM/rendered states, pagination, network traffic and the internal APIs used by the website. Record sanitized evidence, date, scope, relevant request/response semantics and limitations; do not guess source behavior from another agency or treat fixtures as a substitute for this observation. If the session is unavailable or the shared lane is busy, report the required observation as pending and keep the affected change active. Preserve the profile and operator-owned tabs; never launch a substitute profile or restart Chrome as routine investigation.
3. **Prefer efficient production collection.** Use the observed source contracts to prefer direct HTTP/API requests and parsing for recurring crawls wherever feasible. Reuse pooled asynchronous connections and avoid Selenium or full-page/headful automation as the default collection architecture. If an operation demonstrably requires browser state or rendering, document the observed reason and use the smallest necessary attached-browser operation with bounded resources. This agency rule does not alter existing Google/Neshan browser transport contracts.
4. **CPU and memory management are critical design requirements.** Bound concurrency, queues, tabs, request/pagination budgets, timeouts, retries and retained response sizes. Stream or batch observations, persist incrementally, reuse checkpoints/cache where valid and avoid redundant full scans or loading entire archives into memory. Preserve pacing and resumability; efficiency does not justify aggressive traffic. Close only resources created by the crawler.
5. **Verify architecture, source fidelity and resource use.** For new or changed crawler runtime behavior, test the shared contract and source fixtures, compare against scoped CDP observations, and record the representative workload, request count, concurrency, elapsed time, available peak-memory/CPU observations and measurement limitations. Document transport/browser-fallback decisions and resource bounds in the OpenSpec design before implementation. Do not claim performance measurements or live verification that did not occur.

## Project constraints

- The app combines Neshan/Google Maps collection, agency crawlers, a normalized tour catalog and a private Telegram Mini App. [README.md](README.md) and [docs](docs/) describe interfaces.
- Preserve the running operator Chrome and shared CDP lane. Use the existing loopback session; never restart it or close operator-owned tabs as routine cleanup. Do not restart deployed services for documentation work.
- Keep provider checkpoints, agency raw archives and normalized catalogs separate. Preserve resumability, partial-status reporting and evidence provenance.
- Only show fresh, positively evidenced current tour offers in the app. Empty native upcoming-filter results cannot erase independent qualifying availability evidence. Published offers do not guarantee inventory.
- Departure/destination filters must match exact source locations/aliases. Preserve every evidenced itinerary stop in order with arrows. Do not infer stops from connecting flights or collapse alternative origins into one trip.
- Never read or publish deployment credentials to fill documentation. Cookies, authorization headers, Telegram secrets and user/job data stay private. Use placeholder environment variable names in examples.
- Use `.venv/bin/python` for project verification. Select relevant tests first; the isolated baseline command is `.venv/bin/python -m unittest discover -s tests -v`. Live browser checks need a suitable idle session and an explicit account of their scope.

## Reporting

Summarize the delivered change, verification results, remaining limitations and OpenSpec change/archive path. Do not present a bounded crawl as exhaustive or a skipped check as passed.

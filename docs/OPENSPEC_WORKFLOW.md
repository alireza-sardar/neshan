# OpenSpec workflow for this project

## Permanent rule

Every feature or system change must begin with a named OpenSpec change or an update to the appropriate active change. This includes small fixes, refactors, dependencies/configuration, schema/data migrations and documentation. Create or update the proposal, needed spec files, design and tasks **before dependent implementation**. Read-only investigation needs no change folder.

[AGENTS.md](../AGENTS.md) is the durable owner rule. [config.yaml](../openspec/config.yaml) injects project context and artifact rules into OpenSpec instructions. These are agent/process requirements; no automatic code-edit blocker, Git hook or CI enforcement is installed.

## Permanent agency crawler rules

For agency provider work, use [$agc](../.codex/skills/agc/SKILL.md), with [$agc-init](../.codex/skills/agc-init/SKILL.md) for a new crawler. These custom project skills apply the policy below and are separate from generated OpenSpec integrations.

Every subsequent agency crawler must inherit the shared `BaseTravelCrawler` ABC, implement `agency`, `capabilities`, `discover_tours`, `collect_tour` and `normalize_tour`, register through the shared registry and emit validated shared bundles. Source variations stay inside the agency implementation; shared orchestration, checkpoints, provenance and explicit unsupported capabilities remain common. See [agency-framework](../openspec/specs/agency-framework/spec.md) and [agency onboarding](../README.md#add-another-agency).

Every new agency implementation or agency debugging change must directly observe the relevant website DOM/rendered states, pagination, traffic and website-used internal APIs through Playwright attached to the existing known-profile operator Chrome over the configured loopback CDP port (default `http://127.0.0.1:9339`). Preserve the operator profile, pre-existing tabs and shared lane; do not restart Chrome or launch a substitute profile. Record sanitized dated scope, request/response semantics, session dependencies, failures and limitations. If the required session is unavailable/busy, record the observation as pending and keep the affected change active; fixture checks cannot replace required source observation. See [crawler-audits](../openspec/specs/crawler-audits/spec.md).

Before onboarding a provider, use the [agency source quality gate](AGENCY_SOURCE_QUALITY.md) to verify the requested tour scope has source-owned route, timing, applicable transport/accommodation, coherent price and fresh positive current-offer evidence. Record sampled template counts and a supported/unknown/conflicting matrix; restrict or decline unsuitable sources. Use source-specific negative overrides and retain historical evidence rather than publishing stale offers. Inspect narrative text, section/bullet/day ownership and contradictions even without tables or JSON; the developer agent converts evidenced prose into tested deterministic extraction rules. These are future-provider acceptance requirements, not a retrofit to existing Tahagasht behavior.

Use those observations to design efficient recurring collection. Prefer verified HTTP/API requests and parsing with connection reuse, bounded concurrency and incremental persistence wherever feasible. Selenium or full-page/headful automation is not the default crawler architecture. Document any observed need for browser state/rendering and restrict attached-browser work to the smallest necessary scope. This policy leaves existing Google/Neshan browser contracts intact.

CPU and memory management are critical, explicit design concerns: bound queues, tabs, response retention, request/pagination budgets, timeouts and retries; stream/batch, reuse valid caches/checkpoints and avoid repeated full scans or whole-archive memory loads. Keep pacing and truthful partial results. For new or changed crawler runtime behavior, verification records the representative workload, request count, concurrency, elapsed time, available peak-memory/CPU observations and measurement limitations. Record these decisions before dependent implementation and close only owned resources.

These rules live in root agent instructions, OpenSpec context and canonical contracts, outside generated skills. Documentation-only policy work does not itself require website observation or a crawler benchmark, and cannot establish that existing implementations satisfy the new verification expectations.

## Where information belongs

| Location | Role |
| --- | --- |
| `openspec/specs/<capability>/spec.md` | Canonical delivered behavior: purpose, normative requirements, scenarios |
| `openspec/changes/<change>/proposal.md` | Motivation, scope, affected capabilities and impact |
| `openspec/changes/<change>/specs/<capability>/spec.md` | Proposed additions, full modifications, removals or renames |
| `openspec/changes/<change>/design.md` | Implementation decisions, compatibility, verification, migration/rollback |
| `openspec/changes/<change>/tasks.md` | Numbered implementation/verification checkboxes |
| `openspec/changes/<change>/verification.md` | Actual evidence, commands, outcomes and limitations |
| `openspec/changes/archive/<date>-<change>/` | Completed history, retaining original deltas |

Use the [capability index](../openspec/README.md) to find contracts and source/test evidence. The initial baseline records existing features in one retrospective adoption. It does not reconstruct historical implementation dates or invent old proposals.

## Installed integration and version authority

The adoption used OpenSpec **1.4.1**, schema `spec-driven`, and these installed Codex skills:

- `$openspec-propose`: prepare planning artifacts.
- `$openspec-explore`: investigate requirements/design before implementation.
- `$openspec-apply-change`: implement and verify tracked tasks.
- `$openspec-sync-specs`: reconcile deltas with canonical specs when needed.
- `$openspec-archive-change`: validate completion, synchronize and archive.

Files are in `.codex/skills/`. Invocation syntax depends on the Codex client; setup also advertises `/opsx:propose`. Plain language works: “Use openspec-propose for this change.” Restart the IDE after initialization if skill/command discovery has not refreshed.

The [upstream manuals](https://github.com/Fission-AI/OpenSpec/tree/main/docs) have advanced beyond this installed release, with additional workflows and `.agents/skills`. Query `openspec --version`, command `--help`, `status` and `instructions` for actual compatibility. The adoption archive's `manuals-review.md` records the complete reviewed snapshot and differences. Do not upgrade or regenerate integrations merely to perform a feature change.

## End-to-end change procedure

Run from the repository root. Choose a descriptive kebab-case name for the actual work; these examples use a placeholder.

### 1. Inspect and plan

```bash
openspec list
openspec list --specs
openspec show tour-current-availability --type spec
openspec new change fix-tour-availability --description "Describe the requested change"
openspec status --change fix-tour-availability --json
openspec instructions proposal --change fix-tour-availability --json
```

Read relevant canonical specs in full, including scenarios, and related active changes. Update an existing change for the same intent; independently shippable new intent gets its own change. Follow instructions/templates returned by the installed CLI and write each artifact at its indicated path. Repeat `status` and request instructions for each newly ready artifact; dependencies differ by schema/version.

Typical additional calls:

```bash
openspec instructions design --change fix-tour-availability --json
openspec instructions specs --change fix-tour-availability --json
openspec instructions tasks --change fix-tour-availability --json
```

### 2. Maintain coherent behavior deltas

Use exact capability directory names from the inventory. Canonical files have `## Purpose` and `## Requirements`; change files use operation headers:

- `## ADDED Requirements`: new behavior; adoption uses this for behavior newly documented in OpenSpec.
- `## MODIFIED Requirements`: copy the entire existing requirement, then change it, retaining all scenarios that still apply.
- `## REMOVED Requirements`: existing name plus reason and migration.
- `## RENAMED Requirements`: installed template's `FROM`/`TO` syntax; behavior changes also need a full modification.

Example scenario:

```markdown
### Requirement: Exact destination matching
The tour browser SHALL match destination filters against exact source location names, codes or aliases.

#### Scenario: Nearby name is not the same location
- **WHEN** a selected city merely occurs as a substring of another location
- **THEN** the other location is not selected by that exact city filter
```

Use exactly four hashes for scenario headings. Keep requirements testable with inputs, outputs, errors and compatibility. Keep implementation details in design. New capability purposes must be meaningful; check canonical purposes after archive.

### 3. Changes that preserve behavior

All planning artifacts remain mandatory. Explain preserved contracts and concrete maintenance work in proposal/design/tasks. OpenSpec 1.4.1 requires at least one delta for strict change validation and does **not** implement the newer `skip_specs: true` metadata behavior. Do not add that unsupported marker or invent a new requirement.

For this installed version, include a preservation delta under `## MODIFIED Requirements` containing the **complete, unchanged existing requirement and scenarios** relevant to the work. Explain in proposal and verification that no behavior change is intended. Normal archive reapplies that identical contract. This is a compatibility procedure, not permission to create fictional behavior. If no domain capability is relevant, use the existing workflow requirement affected by maintenance. Revisit this procedure through a documented change if OpenSpec is later upgraded to support explicit no-spec changes.

### 4. Implement and verify

```bash
openspec instructions apply --change fix-tour-availability --json
openspec validate fix-tour-availability --type change --strict --no-interactive
```

Follow pending tasks. Update planning before continuing work affected by newly discovered requirements/design. Check tasks only after work and its verification are complete. Record commands, outcomes, skipped checks and limitations in `verification.md`.

Use focused tests for affected behavior. The isolated full suite is:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Live checks are separate from fixtures. Preserve the operator browser, shared lane and active user jobs. Report a deferred required check and keep that work active. Structural validation or isolated tests cannot establish current booking inventory, exhaustive coverage or production uptime.

### 5. Synchronize and archive completed work

```bash
openspec status --change fix-tour-availability --json
openspec validate fix-tour-availability --type change --strict --no-interactive
openspec archive fix-tour-availability --yes
openspec validate --specs --strict --no-interactive
openspec list
```

Archive only when required tasks/checks are complete. Normal archive synchronizes deltas and moves the change into dated history. `--yes` suppresses confirmation after completion is established; it does not waive verification. Do not use `--no-validate` or `--skip-specs` for behavioral work. The installed archive creates a placeholder Purpose for new capabilities: replace that metadata with the reviewed delta purpose and validate canonical specs before reporting completion.

Use the sync skill for active canonical reconciliation when needed; read its instructions and compare both sets carefully. Do not copy delta operation headers into canonical specs. For ordinary completed work, prefer normal archive as the synchronization step.

## Project review checklist

Review the affected areas:

- Maps: exact scope, successful-read/action budgets, shared pacing, checkpoint compatibility, partial/completeness reporting and provenance.
- Google: UI transport, original/translated resources, collection completeness, explained rankings and truthful coverage.
- Agencies: shared ABC/registry compliance, scoped known-profile Playwright/CDP DOM/traffic/internal API observation, efficient verified request-based collection, justified browser fallbacks, bounded CPU/memory use, private archives, normalized identities, field evidence and explicit unsupported capabilities.
- Tours: fresh positive evidence, independent eligibility despite empty upcoming results, sold-out/past exclusions, same-offer price/currency, exact locations and every evidenced route stop in order with arrows.
- Telegram: signed identity, private sessions/jobs, quotas/queue, cancellation, saved results, privacy and safe HTML rendering.
- Operations: preserve credentials, operator-owned tabs, checkpoints and active jobs; record rollback/deployment evidence where needed.

Report what changed, verification, limitations and the OpenSpec change/archive path. Keep the guide, owner rule and canonical contracts coherent.

# Adoption verification

## Scope and delivery

Verified on 2026-10-11. This is a retrospective baseline of existing runtime behavior plus new permanent OpenSpec governance. The proposal, design, 25 initial capability deltas and tasks describe the complete Maps, agency/catalog, tour browser, Telegram and operations flows. No historical implementation dates or individual past change proposals are invented.

Delivered policy: root `AGENTS.md`, populated `openspec/config.yaml`, `docs/OPENSPEC_WORKFLOW.md`, capability/source/verification index at `openspec/README.md`, and a root README entry point. The agent/process rule covers every future feature/system change before implementation. It is outside generated integration files; no automated code-edit blocker or CI enforcement is claimed.

## Research and semantic evidence

- Read the upstream README, all 27 Markdown usage manuals under `docs/`, default schema and four templates at the pinned commit recorded in [manuals-review.md](manuals-review.md).
- Read all five initialized Codex skills and installed CLI instructions/help. Verified OpenSpec 1.4.1 compatibility against its local metadata, validator and archive implementation.
- Read existing project usage/protocol/deployment documents; inspected source, entry points and tests. The capability index links every domain to source and automated/manual verification starting points.
- Reviewed the contract inventory against the end-to-end flows. Explicitly retained budgets/resume/completeness, exact source geography, original/translated Google resources, ranking explanations, private signed sessions/jobs, quotas/cancellation, raw-versus-normalized agency data and price/evidence semantics.
- Reviewed current-tour rules against availability/normalization/browser code and tests: independent positive offers survive empty native upcoming responses; expired/sold-out/stale records remain excluded; exact location equality and all evidenced route stops retain source order.

The index is capability-level traceability. It does not assert one automated test per scenario. Runtime behavior is retrospective; the new workflow policy is verified by files and CLI context rather than fictional runtime tests.

## Existing isolated test suite

Command:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Actual result: **202 tests ran in 26.916 seconds; 201 passed, one skipped; no failures/errors.**

Skipped: `test_tahagasht.DOMTests.test_actual_browser_parser`, which requires `TAHAGASHT_TEST_CDP` for an attached-Chrome DOM check. It was not presented as passed. Other availability DOM fixture tests ran in isolated test browsers. No fresh live-source audit, production uptime check or booking inventory confirmation was required for this documentation adoption.

## Structural and preservation checks

| Check | Result |
| --- | --- |
| Proposal capability names versus delta directories | Exactly the same 25 names |
| Requirement/scenario inventory | 148 requirements, 231 scenarios |
| Source/evidence paths | Every indexed path exists |
| Project context and rules | Returned by `instructions` for proposal, specs, design and tasks |
| Strict change validation | Passed with no issues; see [validation-change.json](validation-change.json) |
| Documentation links | Existing links resolve; canonical/archive links are checked after publication |
| Generated integration/runtime preservation | Snapshot of 103 runtime/test/script/UI/integration files taken before publication; final comparison recorded below |

Commands used:

```bash
openspec --version
openspec instructions proposal --change baseline-existing-neshan-system --json
openspec instructions specs --change baseline-existing-neshan-system --json
openspec instructions design --change baseline-existing-neshan-system --json
openspec instructions tasks --change baseline-existing-neshan-system --json
openspec instructions apply --change baseline-existing-neshan-system --json
openspec validate baseline-existing-neshan-system --type change --strict --no-interactive --json
```

Path/inventory checks also verified exact declared capabilities, counts, all local evidence paths and all injected artifact rules. No source code, dependencies, credentials, operator browser, persisted customer data or deployed service was changed by adoption.

## Limitations

OpenSpec validation checks document structure, not semantic implementation. Fixture success does not prove provider-wide coverage, stable private endpoints or reservable inventory. Bundled boundaries are approximate; bounded crawls remain bounded. Live protocol/operational observations stay dated in their existing audit documents. Final tour booking needs agency confirmation. Mandatory future workflow is repository policy, not an installed CI gate.

## Publication outcome

Completed normal validated archive:

```bash
openspec archive baseline-existing-neshan-system --yes
openspec validate --specs --strict --no-interactive --json
openspec list
```

- Archive: `openspec/changes/archive/2026-10-11-baseline-existing-neshan-system/`.
- Normal synchronization created all 25 canonical specs with 148 added requirements. All 12 adoption tasks were complete before archive.
- Archive emitted the non-blocking suggestion to split changes with more than ten deltas. The single retrospective adoption was retained as designed; it establishes an empty spec inventory without fabricating historical feature changes. Strict change validation had no issues.
- Replaced the installed archive's 25 placeholder purposes with their already reviewed delta purposes, as documented in the version compatibility procedure.
- Compared canonical requirement/scenario bodies against archived deltas: all preserved exactly. No placeholder purpose remains.
- Strict canonical validation: **25 passed, zero failed, no issues**. See [validation-specs.json](validation-specs.json).
- All local file links in the owner rule, workflow guide, capability index and README resolve after publication.
- Final SHA-256 comparison: all 103 snapshotted runtime/test/script/UI/generated-integration files unchanged during publication. This adoption only delivered documentation/configuration/specification files.
- `openspec list` reports **No active changes found**.

The baseline and durable workflow are complete; subsequent implementation must create or update the appropriate OpenSpec change.

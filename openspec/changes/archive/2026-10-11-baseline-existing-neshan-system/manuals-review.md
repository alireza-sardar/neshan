# OpenSpec manual review

Reviewed the upstream README and **all 27 Markdown documents under docs/** at commit `9111a7654d7800391459431fff4eaf66e33a3d2e`, plus the default schema and four artifact templates. Read all five locally installed Codex skills. The snapshot was cloned outside the project; no upstream vendor copy or CLI upgrade was added to this repository.

[Pinned upstream source](https://github.com/Fission-AI/OpenSpec/tree/9111a7654d7800391459431fff4eaf66e33a3d2e) and [per-file review manifest](manuals-manifest.json) (SHA-256 and line count).

## Reviewed usage-manual inventory

| Manual | Lines |
| --- | --- |
| [README.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/README.md) | 269 |
| [docs/README.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/README.md) | 115 |
| [docs/agent-contract.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/agent-contract.md) | 150 |
| [docs/cli.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/cli.md) | 1342 |
| [docs/commands.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/commands.md) | 779 |
| [docs/community.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/community.md) | 21 |
| [docs/concepts.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/concepts.md) | 631 |
| [docs/customization.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/customization.md) | 433 |
| [docs/editing-changes.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/editing-changes.md) | 91 |
| [docs/examples.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/examples.md) | 224 |
| [docs/existing-projects.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/existing-projects.md) | 134 |
| [docs/explore.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/explore.md) | 127 |
| [docs/faq.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/faq.md) | 155 |
| [docs/getting-started.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/getting-started.md) | 291 |
| [docs/glossary.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/glossary.md) | 91 |
| [docs/how-commands-work.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/how-commands-work.md) | 173 |
| [docs/installation.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/installation.md) | 206 |
| [docs/migration-guide.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/migration-guide.md) | 604 |
| [docs/multi-language.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/multi-language.md) | 132 |
| [docs/opsx.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/opsx.md) | 675 |
| [docs/overview.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/overview.md) | 91 |
| [docs/reviewing-changes.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/reviewing-changes.md) | 143 |
| [docs/stores-beta/user-guide.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/stores-beta/user-guide.md) | 462 |
| [docs/supported-tools.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/supported-tools.md) | 257 |
| [docs/team-workflow.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/team-workflow.md) | 74 |
| [docs/troubleshooting.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/troubleshooting.md) | 195 |
| [docs/workflows.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/workflows.md) | 552 |
| [docs/writing-specs.md](https://github.com/Fission-AI/OpenSpec/blob/9111a7654d7800391459431fff4eaf66e33a3d2e/docs/writing-specs.md) | 103 |

## Applied guidance

- Use capability contracts and one retrospective adoption when adding OpenSpec to an existing project. Preserve historical honesty instead of fabricating prior change histories.
- Keep canonical specs, proposed deltas and archived workflow history distinct. Follow installed schema dependencies and instructions.
- Use normative requirements with scenario headings, full MODIFIED blocks, explicit removal migration and exact rename pairs.
- Keep source implementation decisions and compatibility in design; track real implementation/verification tasks. Archive only completed work.
- Inject concise project context/rules, keep permanent owner instructions outside generated integration files, and link detailed evidence.
- Use one local project with the default schema; external stores, custom schemas and upstream optional workflows are unnecessary here.

## Installed-version compatibility findings

| Topic | Upstream snapshot | Installed 1.4.1 / project handling |
| --- | --- | --- |
| Codex integration | Documents `.agents/skills` and additional workflows | Preserve the five initialized `.codex/skills`; no regeneration or upgrade |
| No behavior change | Describes `skip_specs: true` | Metadata/validator lacks this behavior; use a complete unchanged preservation delta and record that behavior is unchanged |
| New capability Purpose | Archive copies supplied delta Purpose | Installed specs-apply creates a placeholder; replace metadata with the reviewed Purpose after archive, then strictly validate |
| Workflow commands | Includes newer update/review experiences | Use installed skills plus CLI `status`, `instructions`, `validate`, and normal `archive` |
| Enforcement | Config supplies context/rules | Root AGENTS.md establishes owner policy; structural validation is not an automatic implementation or CI gate |

Installed behavior was checked using CLI help/instructions and local archive, metadata and validation implementation. No unsupported upstream command is required by the project guide.

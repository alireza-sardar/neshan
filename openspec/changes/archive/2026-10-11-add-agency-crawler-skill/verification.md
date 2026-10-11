# Agency crawler Codex skill verification

Date: 2026-10-11.

## Delivered scope

Created the project-owned `neshan-agency-crawler` skill with `SKILL.md` and `agents/openai.yaml`. Root instructions, README onboarding and the workflow guide link it. The local Codex discovery entry at `/home/sapo/.codex/skills/neshan-agency-crawler` is a symlink to the tracked project folder, so there is one maintained copy. No existing entry was overwritten and normal automatic invocation remains enabled by default.

The skill covers OpenSpec planning, real DOM/traffic/internal API investigation via the existing known-profile Playwright/CDP session, all five required ABC components, registry/catalog integration, verified efficient HTTP/API collection, minimum evidenced browser fallbacks, bounded resource use, source/checkpoint verification and truthful completion/reporting. It reads current project policy/schema rather than copying their full contents.

## Actual verification

- Bundled initializer: PASS, run through `.venv/bin/python`; generated only the required skill entrypoint and UI metadata, with no extra resources/scripts/placeholders retained.
- `PYTHONPATH=/usr/lib/python3/dist-packages .venv/bin/python /home/sapo/.codex/skills/.system/skill-creator/scripts/quick_validate.py .codex/skills/neshan-agency-crawler`: PASS, `Skill is valid!`. The first attempt to load the validator showed PyYAML absent from the venv. Validation used the already installed system PyYAML through command-local PYTHONPATH; no application dependency or environment installation changed.
- `.venv/bin/python` metadata/reference/discovery checks: PASS. Valid frontmatter and UI YAML, scoped skill name/description, prompt names `$neshan-agency-crawler`, UI description is within its supported length, implicit invocation remains enabled by default, project-root resolution and every linked skill reference exist, onboarding links resolve to the same entrypoint, and the discovery symlink resolves to that maintained folder.
- Exact preservation-delta check: PASS. Durable policy ownership and both retained scenarios are identical to the canonical requirement.
- Manual workflow review (instruction review, not end-to-end crawler execution): a source supporting direct requests leads to verified pooled HTTP/API collection; browser-session-dependent APIs require an observed reason and bounded fallback; an unavailable/busy known CDP session leaves required observation pending without launching another profile; a source change requires updated artifacts, regressions and evidence/resource verification before completion. Each path preserves the shared ABC and existing operator/privacy boundaries.
- `git diff --check -- AGENTS.md README.md docs/OPENSPEC_WORKFLOW.md`: PASS.
- `openspec validate add-agency-crawler-skill --type change --strict --no-interactive`: PASS.
- `openspec archive add-agency-crawler-skill --yes`: PASS through normal validation/synchronization. Post-archive strict canonical validation passed all 25 specifications; the workflow canonical file remained unchanged.

## Naming refinement

The owner refined the skill names during finalization. The intermediate implementation above was reorganized as `agc` with the `agc-init` new-provider subskill in the subsequent `organize-agc-skill-family` change. This record retains the original authoring evidence; the final maintained folders and discovery entries use those final names.

## Limitations

Skill creation does not itself implement a new crawler or prove a future provider works. No live browser, network-source audit, performance benchmark or application regression suite was run for this authoring change; no runtime application code changed. The installed skill's on-disk discovery entry is verified, but this running Codex session's skill catalog refresh is not proven. A new session may be needed to discover the skill. A moved/deleted checkout requires relinking, and another machine needs its own discovery entry.

Existing generated OpenSpec skills, ongoing Tahagasht edits, operator Chrome/profile/tabs, shared CDP lane, archives/catalogs and deployed services were preserved. Nothing was published or deployed.

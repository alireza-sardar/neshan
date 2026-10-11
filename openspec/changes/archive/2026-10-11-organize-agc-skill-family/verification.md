# AGC skill-family verification

Date: 2026-10-11.

## Delivered scope

The final project-owned skill names are `agc` and `agc-init`. AGC carries the shared agency-crawler rules and extension/debugging workflow; new-provider requests route to AGC Init, which reads the parent and performs focused new-agency implementation/integration. Both skill folders include `SKILL.md` and `agents/openai.yaml`, remain automatically selectable by default and are linked from root instructions, README onboarding and the workflow guide.

Local `/home/sapo/.codex/skills/agc` and `/home/sapo/.codex/skills/agc-init` symlinks point to the maintained project folders. The intermediate `neshan-agency-crawler` folder was renamed and only its verified task-created discovery symlink was removed. The preceding authoring archive remains as history.

## Actual verification

- Bundled initialization/UI generation through `.venv/bin/python`: PASS. Both prompt examples use their actual `$agc` / `$agc-init` names. The UI generator's first rename invocation encountered missing PyYAML; it was rerun successfully with the already installed system PyYAML exposed through command-local PYTHONPATH. No application dependency changed.
- `PYTHONPATH=/usr/lib/python3/dist-packages .venv/bin/python /home/sapo/.codex/skills/.system/skill-creator/scripts/quick_validate.py .codex/skills/agc`: PASS, `Skill is valid!`.
- Same bundled validator for `.codex/skills/agc-init`: PASS, `Skill is valid!`.
- `.venv/bin/python` metadata/reference/discovery checks: PASS. Frontmatter names, UI prompts and supported description lengths match; implicit invocation stays enabled by default; 20 AGC references and the AGC Init parent reference resolve; both discovery entries point to their maintained folders; all three project documents link both final skills; the intermediate name is absent from current instruction/onboarding documents and discovery.
- Manual routing/workflow review (not end-to-end execution): a new provider uses `agc-init` with `agc` common guidance; existing provider debugging/extension uses `agc`; both paths require known-profile CDP observation and leave a busy/unavailable session pending without launching a replacement. Verified request-based collection is preferred, session-dependent browser work needs an observed bounded fallback, and missing resource/live checks are not reported as passed. Skill composition does not request subagent delegation.
- Exact preservation-delta check: PASS. Durable policy ownership and both scenarios match the complete canonical requirement unchanged.
- `openspec validate organize-agc-skill-family --type change --strict --no-interactive`: PASS.
- `openspec archive organize-agc-skill-family --yes`: PASS, normal validated archive synchronized the unchanged preservation delta and retained the complete artifacts.
- `openspec validate --specs --strict --no-interactive`: PASS, all 25 specifications passed, zero failed. Exact post-archive comparison confirms the canonical workflow file is unchanged.

## Limitations

This delivers reusable skill instructions and local discovery entries, not an implemented agency crawler. No live browser audit, performance benchmark or application regression suite was run for this skill-only change; no crawler runtime, database or deployment changed. On-disk discovery is verified, but the running Codex session's refreshed catalog is not; a new session may be needed. Moving the checkout requires relinking, and other machines need their own local entries.

Generated integrations, existing permanent rules, ongoing Tahagasht edits, browser/profile/tabs, shared lane, private archives/catalogs and services remain untouched. Any final commit includes only the custom skills, narrow documentation and the two authoring archives.

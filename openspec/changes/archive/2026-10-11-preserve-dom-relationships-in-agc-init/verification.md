# Verification — 2026-10-11

## Delivered scope

Updated the project-owned `.codex/skills/agc-init/SKILL.md` with a conditional DOM relationship section for both HTTP HTML parsing and rendered DOM digestion. It requires meaningful ownership boundaries, shared/individual field scope, group/member identities and provenance, original membership/order and preservation through normalization, persistence, exports and app display. Acceptance now checks associations and explicit unknowns across those stages.

The motivating hotel defect is linked to its existing archived source verification. Source selectors, APIs and exact card counts are not prescribed for new agencies. Shared combinations require actual source structure/labels; a generic container with several hotels is not automatically a combination. Display order alone does not establish travel chronology.

## Checks

- Skill-creator validator initially could not import PyYAML in the project virtual environment. Re-ran with the existing host PyYAML exposed for this command only: `PYTHONPATH=/usr/lib/python3/dist-packages .venv/bin/python /home/sapo/.codex/skills/.system/skill-creator/scripts/quick_validate.py .codex/skills/agc-init` → **Skill is valid!** No dependency was installed or project configuration changed.
- All **three local Markdown references** resolved, including the new archived hotel-defect evidence link.
- `git diff --check` passed.
- `openspec validate preserve-dom-relationships-in-agc-init --type change --strict --no-interactive` passed before skill edits and after the completed guidance.

## Manual scenario review

| Onboarding scenario | Reviewed guidance |
| --- | --- |
| Source-established hotel combination with shared rates | Retain all members and their individual facts; reference the complete group from the shared rate. |
| Repeated hotel/room/date labels across groups | Distinct capture-scoped group/member references; avoid positional or name-only joins that lose ownership. |
| Header/span/referenced panel or incomplete member | Demonstrated row/header/panel scope; unknown/partial association when ownership or members cannot be resolved. |
| Order and acceptance | Original member order/cardinality/provenance survives persistence and consumers; verify relationships in fixtures and scoped source observations; source itinerary evidence is needed for travel chronology. |

Reviewed the diff against existing parent routing, shared ABC, known-profile CDP observation, HTTP preference, resource/lifecycle, privacy, checkpoint/version and OpenSpec instructions: these contracts remain intact. Frontmatter and invocation metadata were preserved. The entrypoint remains self-contained with no new helper/reference files.

## Limitations

This is a documentation/onboarding instruction change, not runtime enforcement or a compliance audit of existing crawlers. No fresh live-source collection, resource benchmark, implementation tests, data migration, deployment or service restart was needed or performed. The prior Tahagasht evidence supports the motivating case without claiming broader live coverage. Unrelated Hipersia worktree changes were preserved.

## Finalization

Normal `openspec archive preserve-dom-relationships-in-agc-init --yes` synchronized the onboarding requirement and preserved all artifacts at `openspec/changes/archive/2026-10-11-preserve-dom-relationships-in-agc-init/`. Strict canonical validation after archive: **26 passed, 0 failed**.

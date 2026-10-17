## Scope

Documentation-only refinement of the parent `$agc` skill from the completed Narvan crawler and Tours integration. The skill now points to the existing detailed child workflows for offline normalization, phrase-owned semantic review, source-backed price basis and ongoing refresh. No crawler code, catalog rows, service, or browser state was changed.

## Checks

- `openspec validate refine-agc-narvan-lessons --type change --strict --no-interactive` — valid.
- `python3 /home/sapo/.codex/skills/.system/skill-creator/scripts/quick_validate.py .codex/skills/agc` — `Skill is valid!`. The first attempt with `.venv/bin/python` lacked PyYAML (`ModuleNotFoundError: yaml`); the system Python has PyYAML 6.0.3, so the validator ran there without altering project dependencies.
- `.venv/bin/python` standard-library check — all 26 skill links resolve (including heading anchors), and the agency-framework preservation delta equals the full existing canonical requirement and six scenarios byte-for-byte after trimming outer whitespace.
- `git diff --check` — clean.
- `openspec archive refine-agc-narvan-lessons --yes` — archived as `2026-10-17-refine-agc-narvan-lessons`; the unchanged preservation delta synchronized without a canonical spec diff.
- `openspec validate --specs --strict --no-interactive` — 29 specs passed, 0 failed.

## Limitations

No source/CDP observation, crawl, runtime tests, full baseline suite or resource measurement was run: this change edits only skill guidance and repeats an unchanged spec requirement. The dated Narvan runtime and deployment evidence remains in its own archived changes; this verification does not reassert current inventory.

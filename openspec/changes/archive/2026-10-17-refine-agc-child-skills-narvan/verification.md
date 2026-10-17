## Scope and source

Documentation-only refinement of `$agc-init` and `$agc-front`. Decisions were checked against the dated Narvan source report (`docs/NARVAN_CRAWLER.md`), the archived `publish-narvan-unified-tours/verification.md`, the parent `$agc` guidance and current agency-framework spec. The source report records page-owned calendars with different numeric month mappings; the rollout evidence records distinct cart/registration previews and one successful scheduled refresh. This change did not repeat those source or production observations.

## Checks

- `python3 /home/sapo/.codex/skills/.system/skill-creator/scripts/quick_validate.py .codex/skills/agc-init` — `Skill is valid!`.
- `python3 /home/sapo/.codex/skills/.system/skill-creator/scripts/quick_validate.py .codex/skills/agc-front` — `Skill is valid!`.
- `.venv/bin/python` standard-library link and preservation check — all 9 `$agc-init` and 36 `$agc-front` relative links/heading anchors resolve; both complete preservation requirements match canonical `agency-framework` text unchanged.
- `openspec validate refine-agc-child-skills-narvan --type change --strict --no-interactive` — valid.
- `git diff --check` — clean.
- `openspec archive refine-agc-child-skills-narvan --yes` — archived as `2026-10-17-refine-agc-child-skills-narvan`; synchronizing the two identical preservation requirements produced no canonical spec diff.
- `openspec validate --specs --strict --no-interactive` — 29 specs passed, 0 failed.

## Limits

No live CDP observation, crawl, catalog mutation, service restart, runtime test suite or resource measurement was performed. Only skill instructions changed; existing dated Narvan evidence is cited rather than represented as a new check. The baseline unit suite was not run because no executable code or contract behavior changed.

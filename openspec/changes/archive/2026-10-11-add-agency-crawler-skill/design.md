## Context

The permanent agency rules are already authoritative in root instructions, OpenSpec context and canonical specs. Existing generated OpenSpec skills live under `.codex/skills/`; this new custom skill should be tracked with the project while discoverable through the local Codex skill directory. The requested skill concerns this project's agency subsystem, not generic web scraping or Maps transport changes.

## Goals / Non-Goals

Goals: a concise, reusable development skill covering OpenSpec planning, observed source contracts, shared ABC integration, efficient collection and honest verification; one maintained project copy and normal automatic discovery.

Non-goals: creating a crawler now, rewriting current providers, live browser investigation, benchmarks, extra scripts/templates without a concrete need, editing generated skills or certifying future runtime behavior.

## Decisions

- Name the skill `neshan-agency-crawler`. Its description targets development/extension/debugging of agency providers in this repository and excludes unrelated generic scraping/Maps tasks. Keep it self-contained as `SKILL.md` plus generated `agents/openai.yaml` with a useful invocation prompt; automatic selection remains enabled by default.
- Resolve repository references relative to the skill's real location, run commands from the project root and read current owner rules/specs/source contracts. Do not freeze the domain schema into a duplicate or copy generated OpenSpec instructions. Read only relevant specs/reference implementations for the requested agency.
- Translate owner rules into decision guidance: plan before implementation; inspect real DOM/traffic/internal APIs via the existing known-profile Playwright/CDP session; compare observed contracts with fixture/output behavior; implement all abstract components and registry integration; prefer verified pooled HTTP/API transport; justify minimum browser fallback; bound work and measure resources honestly.
- Include completion expectations for sanitized observation evidence, ABC/source/checkpoint regression coverage, resource measurements/limitations, strict change validation and normal archive. A missing/busy session leaves required live work pending; do useful independent fixture/planning work without claiming completion. No booking/payment or production deployment is inferred from a development request.
- Use the bundled skill initializer and validator with `.venv/bin/python`. The project venv lacks PyYAML, but a system PyYAML package is already available; expose it only to validation via command-local `PYTHONPATH`, without installing/changing application dependencies.
- Maintain `.codex/skills/neshan-agency-crawler/` in Git and add a local symlink at `${CODEX_HOME:-~/.codex}/skills/neshan-agency-crawler` for discovery. Check for an existing entry before creation and never overwrite one. The link installs the requested skill locally; the project remains its single source. A moved/deleted checkout requires relinking; other machines need their own local discovery entry.
- Link the custom skill from `AGENTS.md`, README onboarding and the workflow guide. Keep permanent policy outside the skill as well, so removal/integration refresh does not erase it. Use a complete unchanged Durable policy ownership preservation delta and verify canonical equality after normal archive.
- Validate metadata/frontmatter, project references, discovery target and representative workflow decisions by focused manual review. No live crawler or performance check is warranted for skill authoring alone. Any commit stages only this skill, narrow docs and its change artifacts.

## Risks / Trade-offs

Duplicated policy drifts → read authoritative repository rules and link current source/contracts; keep the skill focused on applying them.

Skill applied outside the project → explicit Neshan scope and repository detection; resolve the real skill location through the discovery symlink.

Discovery behavior depends on the Codex client/session → verify the on-disk discovery entry and report that creation does not prove this running session has refreshed its skill catalog.

Unrelated ongoing audit changes → preserve existing work and use scoped staging only.

## Rollback

Remove only this custom skill's local discovery symlink and revert its tracked files/docs through an authorized change. No browser, service, data or runtime rollback is needed.

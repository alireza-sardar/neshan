## Context

`agc-init` covers provider construction but not the adapter-to-unified-Tours handoff. The delivered v2 path consists of source-owned `search_facts.py`, reviewed place data, a shared `offer_fact`/indexed projection, the `UnifiedTours` read API and a feature-gated agency-neutral Mini App UI. Today `search_projection.AGENCIES`/`AGENCY_NAMES`, `SearchFilters.agency_ids` and some v2 quote/version paths still enumerate the initial agencies. The skill must identify these real extension points without suggesting per-agency frontend branches.

## Goals / Non-Goals

**Goals:** Add a focused `agc-front` skill, parent/new-provider routing and a repeatable evidence report. Dry-run it against the saved Dalahoo catalog read-only to detect wrong or missing steps.

**Non-Goals:** Onboard another provider, migrate/rebuild the shared catalog, modify the UI or v2 backend, deploy, restart or read private credentials.

## Decisions

- Keep the workflow in `.codex/skills/agc-front/SKILL.md` with relative links to authoritative contracts and code. Add `agents/openai.yaml` because sibling project skills use it. The skill points to `search_facts.py` for source interpretation; `search_entities.py`/`search_audit.py` are examples only when their dated-observation work applies.
- Treat the integration as offer-level. The skill lists each UI fact and the exact projection/reader/agency metadata extension points, including `miniapp.current_bundle`, and requires evidence-backed mapping plus unknown values. Geography uses reviewed exact aliases and provenance, not inferred transport stops or fuzzy matches.
- Require a per-filter congruence table and UI proof. The Dalahoo dry run uses read-only SQL against the saved projection. It cannot repair a mismatched projection; the observed `offer-search-3` store versus `offer-search-4` reader must be reported as a blocker for live v2 responses and benchmark, not silently rebuilt.
- Document rollout as a handoff: merge, offline rebuild, opt-in flag, guarded deploy and smoke/rollback under controller approval. Skill creation itself does none of these actions.

## Risks / Trade-offs

- Static paths and enums can change as the app scales. The skill links the authoritative contract and instructs agents to inspect current code, rather than copying implementation details as a frozen API.
- Current Dalahoo aggregate coverage may expire with freshness. The verification report timestamps its bounded catalog snapshot and separates data checks from unperformed live UI/CDP and performance checks.

## Migration Plan

No runtime migration. Validate the new skill, OpenSpec change and canonical spec, archive and commit only documentation/skill files. The `unified-tours-ui` branch remains untouched; an actual agency integration follows the controller-approved rollout in the skill.

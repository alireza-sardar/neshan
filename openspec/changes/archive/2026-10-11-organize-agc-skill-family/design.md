## Context

The previous authoring change produced and validated the intermediate skill name before the owner's naming refinement. Its archived evidence stays as history. The final skills should be `agc` and `agc-init`, maintained under `.codex/skills/` and discovered through local Codex symlinks.

## Goals / Non-Goals

Goals: a shared agency-crawler entrypoint and a new-provider subskill, both normally discoverable, with one maintained copy of common guidance.

Non-goals: additional speculative lifecycle subskills, compatibility aliases, agent delegation, runtime implementation or live audits/benchmarks.

## Decisions

- Move the intermediate tracked skill folder to `agc`, update frontmatter/UI metadata, and make new-provider requests route to `agc-init`. Keep shared ABC, CDP observation, efficient collection, resource/evidence and OpenSpec guidance in the parent; extension/debugging use that parent workflow.
- Create the sibling `agc-init` skill as a subskill in purpose and routing, with its own frontmatter/UI metadata. It reads `../agc/SKILL.md` before following focused new-provider steps. This is skill composition, not subagent spawning or a new runtime inheritance mechanism.
- Keep current repository policy/contracts authoritative, avoid duplicated schemas and unnecessary helper scripts, and retain the original skill-authoring verification history.
- Update the three project links and use safe discovery entries under the local Codex home. Remove only the intermediate symlink created by this task after verifying its target; never overwrite existing `agc`/`agc-init` entries. New entries point to the maintained folders. A new Codex session may be needed to refresh discovery.
- Use `.venv/bin/python`, bundled metadata tools and validators. Expose existing system PyYAML only through command-local PYTHONPATH for validation; change no application dependency.
- Verify both names/prompts, automatic selection, parent/subskill and repository references, discovery targets, routing and completion boundaries by manual review. Preserve the unchanged canonical workflow requirement using normal validated archive, then validate canonical specs. Any commit stages only the final skills, narrow docs and this/preceding authoring archives.

## Risks / Trade-offs

Parent/subskill drift → `agc-init` reads common guidance from `agc`; it does not duplicate the owner's rules.

Ambiguous routing → descriptions distinguish shared work from initializing a new agency, and the parent explicitly routes new-provider requests.

Stale intermediate discovery link → check identity before removing only that task-created symlink, then verify both final targets.

## Rollback

Revert the skill-family files/links and remove only its verified local discovery symlinks if explicitly requested. No runtime/data/browser rollback is involved.

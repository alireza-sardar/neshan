## Why

The Narvan implementation exposed workflow failures that the parent `$agc` skill does not yet state clearly: an offline normalize command made network requests, a whole-program hash blocked otherwise evidenced routes, and a short-lived eligible cohort needs its first scheduled refresh checked after publication. The child skills and canonical contracts now cover these points; the shared entry skill should direct future agency work to them.

## What Changes

- Clarify that offline normalization must make zero network requests and that missing archived facts require an explicit bounded recapture.
- Clarify phrase-scoped narrative evidence, targeted ambiguity review and source-backed charge basis before marking fields unknown or rejecting a candidate.
- Add a handoff check for short-lived current-offer evidence: arrange a bounded recurring refresh and verify the first scheduled run after publication.
- Remind attached-CDP users to park any window they open immediately and preserve operator windows.

This is guidance maintenance only. It changes no crawler, catalog, API or current-offer contract.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agency-framework`: Preservation delta repeating the existing narrative-source requirement and scenarios unchanged, as required by the installed OpenSpec workflow for a documentation-only change. No spec-level behavior changes.

## Impact

Only `.codex/skills/agc/SKILL.md` and this OpenSpec change are affected. Existing `$agc-init` and `$agc-front` details remain the authoritative procedures for source onboarding and Tours integration. No live source, browser, catalog or service action is part of this change.

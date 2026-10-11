## Why

The Tahagasht hotel-rate defect retained values while losing the source card's relationship between a hotel combination and its prices. Agency onboarding needs an explicit requirement to preserve the relationships evidenced by the DOM whenever collection parses HTML or a rendered DOM.

## What Changes

- Extend `agc-init` with source structure mapping, scoped extraction and relationship provenance that survives normalization and persistence.
- Preserve shared parent groups, individual member facts, table/header associations, alternatives and source order; leave ambiguous relationships unknown.
- Require relationship-focused source/fixture acceptance cases, including repeated names across different groups and complete combinations sharing rates.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agency-framework`: Require DOM relationship preservation in agency onboarding guidance.

## Impact

Changes the project-owned `.codex/skills/agc-init/SKILL.md` and the canonical onboarding contract. Existing parent routing, shared ABC, CDP observation, HTTP preference, efficiency and OpenSpec rules remain. No crawler runtime, database, UI, dependencies or services change. The prior hotel-association archive is supporting evidence; this skill update does not establish compliance of every existing provider.

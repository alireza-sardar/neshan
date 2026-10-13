## Why

Arand's implementation exposed reusable mistakes that the current crawler and app-integration skills leave too easy to repeat: grouped hotel/room rates were flattened, additional costs were blurred with base prices, and a preview-to-production move required coordinated recapture, projection and refresh work. Encode these observed lessons for the next agency without making Arand's selectors universal rules.

## What Changes

- Refine `$agc-init` to require a source-owned rate/stay matrix, explicit price-component completeness, conflict handling, and selective recapture when extraction omitted fields.
- Refine `$agc-front` to verify group-owned offers across normalized data, search/detail and the generic UI, and to make the staged rollout and recurring freshness handoff concrete.
- Keep runtime code, catalog data, service settings and existing canonical behavior unchanged. These are skill-instruction updates only.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agency-framework`: unchanged DOM relationship requirement and scenarios are carried as the installed OpenSpec version's preservation delta for crawler-guidance maintenance.
- `deployment-operations`: unchanged staged deployment requirement and scenarios are carried as a preservation delta for integration-guidance maintenance.

## Impact

Only `.codex/skills/agc-init/SKILL.md`, `.codex/skills/agc-front/SKILL.md`, and this OpenSpec change. No crawler, UI, database or deployment operation is authorized by this documentation change.

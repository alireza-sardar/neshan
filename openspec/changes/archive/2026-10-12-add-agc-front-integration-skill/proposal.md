## Why

Agency onboarding currently ends at validated normalized bundles, leaving the shared Tours projection, filter semantics and Mini App rollout to be rediscovered for each provider. A project-owned `agc-front` handoff will make that integration repeatable while keeping agency-specific UI code out of the unified search.

## What Changes

- Add `.codex/skills/agc-front/` with the actual Tours v2 backend extension points, evidence rules, UI verification, dry-run report and deploy handoff.
- Route new crawler work from `agc` through `agc-init` to `agc-front`, and integrated-agency app-data debugging directly to `agc-front`; update `AGENTS.md`'s skill references.
- Document the agency-to-unified-Tours integration acceptance workflow in the existing `agency-framework` capability. Preserve crawler, catalog and v1/v2 runtime contracts; this change does not onboard or deploy an agency.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agency-framework`: require an evidence-backed shared Tours integration handoff after a provider produces validated bundles.

## Impact

Documentation and skills only: `.codex/skills/agc*`, `AGENTS.md`, the agency framework spec and this OpenSpec archive. No crawler, projection, API, Mini App asset, catalog data, deployment or service restart changes.

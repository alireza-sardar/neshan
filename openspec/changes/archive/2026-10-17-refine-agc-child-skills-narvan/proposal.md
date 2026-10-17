## Why

The parent `$agc` skill now carries Narvan's shared lessons, but the two focused workflows still omit a few decisions demonstrated by its source calendar and first production refresh. Without them, the next crawler can misread a calendar or hand off a current cohort without the evidence needed to keep it current in Tours.

## What Changes

- Add a source-calendar review step to `$agc-init`: identify page-owned event dates, reconcile displayed Jalali months with widget settings and narrative dates, and avoid treating calendar view/publish date or CSS state as a departure or booking signal.
- Make the `$agc-init` handoff include the reviewed cohort's freshness and bounded selective-refresh inputs, separate from broad discovery.
- Clarify in `$agc-front` that a fixed travel date and capacity needing confirmation are independent facts; preview every supported booking method without triggering a booking.
- Require post-publication evidence from the first scheduled refresh, with per-agency result, current count, freshness and warnings, and distinguish controller-supplied checks from independently reproduced checks.

This is documentation-only skill guidance. It changes no crawler, API, UI, catalog or deployed service behavior.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agency-framework`: preservation delta repeating its existing source-qualification and shared Tours handoff requirements with all retained scenarios unchanged, as required for documentation-only maintenance by the installed OpenSpec workflow. No spec-level behavior changes.

## Impact

Only `.codex/skills/agc-init/SKILL.md`, `.codex/skills/agc-front/SKILL.md` and this OpenSpec change are affected. The parent `$agc` and canonical contracts remain authoritative. No live site, CDP, database, service or deployment work is authorized by this change.

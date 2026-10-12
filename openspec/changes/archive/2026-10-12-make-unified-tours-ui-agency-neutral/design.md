## Context

The unified v2 UI is already merged behind a disabled feature flag. Its core still suppresses images for one agency ID and chooses a named agency for two preview failure modes. The production v2 response provides `image.generic` and meta `agencies[].name_fa`, so those runtime exceptions are unnecessary.

## Goals / Non-Goals

**Goals:** Make image display, agency labels, and preview failure behavior independent of agency identity; catch future hard-coded names before merge.

**Non-Goals:** Backend or crawler changes, fixture regeneration, deployment, production flag changes, or changes to v1 Tours.

## Decisions

- `cardImageSource` ignores agency identity and suppresses only missing images or `image.generic === true`. A missing flag means the image is eligible; this follows the explicit v2 contract rather than guessing from agency. The existing URL safety check and thumbnail treatment remain.
- UI agency labels are looked up by ID in loaded meta `name_fa`. If the meta row is unexpectedly absent, use the generic word «آژانس», not search/detail payload names or an ID. Preview warning codes remain generic and are prefixed with that meta label.
- Preview `warning` and `stale` modes read target IDs from `fixture.states.partial_failure` and `fixture.states.stale_agency`. Their source-specific values remain in the preview JSON and its builder. The runtime core contains only generic interpretation, while the real adapter continues to use v2 HTTP responses.
- A Python test enumerates registered agencies from the shared registry and scans `unified-tours*.js` plus `tours-gate.js` for each slug and Persian name. Node tests use arbitrary agency IDs to verify image behavior and fixture-selected warning/stale states. Fixture files and tests are outside the runtime asset scan.
- Update the preview guide's image policy wording to the generic flag rule; retain its dated catalog/sample and browser observations as historical evidence.

## Risks / Trade-offs

- Incorrect upstream `image.generic` metadata could show a promotional asset. The source owns that flag; the UI must not maintain a second agency-specific policy. Existing `generic: true` suppression remains covered by tests.
- Missing meta agency records produce a neutral label until metadata arrives. No source-provided English or bilingual fallback is shown.

## Migration Plan

Strictly validate and archive this change on the isolated branch. The controller merges separately; v2 stays gated by `TELEGRAM_TOURS_V2_ENABLED` until controller rollout. Reverting this branch restores the previous UI behavior before merge.

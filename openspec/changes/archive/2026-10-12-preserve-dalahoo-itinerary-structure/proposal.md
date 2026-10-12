## Why

Dalahoo's published daily paragraphs can place an icon and a decorative `=` between narrative and a short source label. Flattening the DOM turns those separate fragments into a misleading sentence in the v2 detail view.

## What Changes

- Preserve each source-owned daily fragment in display order, with the original flattened text retained as extraction evidence.
- Render normalized itinerary line boundaries in the unified Tours detail, including on narrow screens.
- Regress the source icon/separator pattern and verify Tahagasht itinerary text remains unaffected.
- Document the recapture and normalization required for already persisted Dalahoo details; no shared catalog or deployment mutation is part of this change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `dalahoo-archive`: Preserve source-authored daily fragment structure alongside original evidence.
- `tour-normalization`: Retain evidenced line boundaries within daily program descriptions.
- `telegram-tour-browser`: Display those line boundaries in agency-neutral detail rendering.

## Impact

Dalahoo detail extraction and normalizer, shared itinerary text in normalized bundles, the source-fidelity verifier, source fixtures/tests, and the Dalahoo refresh runbook. The existing unified Tours detail already honors newline whitespace, so no frontend code change is planned. Prices, routing, eligibility, offer identity, and v2 search projection facts are preserved. Existing parsed archives cannot reconstruct lost DOM boundaries and require source recapture before re-normalization.

## Why

Dalahoo's current-offer evidence expires after 24 hours, but the six-hour tour timer refreshes only Tahagasht and Arand. Dalahoo's live offer count has already fallen sharply and will continue to fall without a scheduled, bounded source check.

## What Changes

- Add an independent, registry-gated Dalahoo step to the existing tour refresh script.
- Add a Dalahoo live-crawl scope for primary-listed candidates, avoiding historical sitemap-only detail work during routine refresh while retaining the site's existing listing and cached sitemap discovery.
- Treat incomplete Dalahoo coverage or exhausted budgets as a failed agency step so the timer reports partial failure rather than success.
- Document source request/time/day budgets and verify one production refresh restores positively evidenced offers without restarting services.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `deployment-operations`: scheduled current tour refresh includes enabled Dalahoo and reports incomplete bounded refresh independently.

## Impact

`scripts/refresh_telegram_tours.py`, Dalahoo's scoped CLI/provider/store path, focused tests, Dalahoo refresh documentation, and this OpenSpec change. No UI/API contract, projection schema, source classifier or timer unit changes. The user forbids Chrome in this work order; prior scoped Dalahoo source observations remain the source contract for this scheduling fix.

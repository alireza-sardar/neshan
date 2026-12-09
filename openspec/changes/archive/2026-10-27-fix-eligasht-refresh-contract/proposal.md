## Why

The deployed Eligasht periodic refresh passed a request/time budget that its
transport constructor rejected before making a request. Its failed run left
Eligasht unavailable while the other agencies continued. The same production
observation exposed a stale Dalahoo partial-refresh warning after a successful
new Dalahoo run.

## What Changes

- Keep the Eligasht refresh command and crawler transport limits in one tested,
  compatible contract, including an exact no-network argv regression.
- Exercise that exact command against only private catalog/archive copies and
  record resource measurements.
- Make search-agency refresh warnings reflect the latest relevant run rather
  than a historical failure when a later refresh succeeds.
- Document measurement of the refresh-service memory phases and a bounded
  follow-up if a runtime limit is needed.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `tour-catalog`: agency projection status must be based on the latest relevant
  refresh outcome, while failures remain isolated from other agencies.

## Impact

- `scripts/refresh_telegram_tours.py`, Eligasht transport validation and their
  tests.
- Search-projection refresh-state handling and tests.
- A private copy-only rehearsal; no production catalog write, restart or deploy.

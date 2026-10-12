## Why

The owner requests that Hipersia comply with the revised agc-init lifecycle requirements. Its existing pooled GET collector lacks explicit request/overall-time budgets and decoded DOM limits, refetches successful discovery on resume, overwrites membership with partially parsed pages, and cannot selectively re-extract archived HTML after parser changes.

## What Changes

- Add explicit bounded HTTP lifecycle, total attempt/time/page/pending-work budgets, GET throttling handling, cancellation cleanup and truthful partial status.
- Persist discovery checkpoints/staging and detail work; reuse completed discovery on resume and replace list membership only after a recognized complete staged inventory.
- Reject schema drift and malformed empty inventories; bound HTML node/depth/text and pagination complexity before expensive extraction.
- Version offline parsing independently of immutable public captures and normalized catalog checkpoints, reprocessing saved evidence without HTTP or Chrome.
- Extend focused regression/live acceptance and documentation, recording active/idle memory and actual transport concurrency.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `hipersia-archive`: strengthen bounded resumable archive behavior with staged discovery, offline parser versions and resource lifecycle guarantees.

## Impact

Hipersia collector, parser, SQLite additive schema, provider integration, CLI, audit acceptance and documentation/tests. Preserve existing archived snapshots and their hashes, shared ABC/events/catalog contracts, source money/dates/routes/unknowns, current-offer policy, unsupported Hipersia quotes and all other providers. No new dependencies or deployment. Observe the existing known-profile Chrome/CDP session before dependent source changes; keep the change active if required live observation cannot complete.

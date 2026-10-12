## Why

The merged v2 Tours UI still hides images by a specific agency ID and names a specific agency in preview warning logic. Those runtime exceptions would misrepresent a new agency's images and make the shared search less extensible before the feature flag is enabled.

## What Changes

- Render offer images solely according to the offer's `image.generic` metadata and presence of an image URL.
- Derive every displayed agency name from v2 meta `name_fa`, with a neutral label if metadata is unavailable.
- Make preview warning and stale states use agency identifiers carried by fixture data, not runtime constants.
- Add a registry-driven test that rejects agency slugs and Persian names in the runtime unified Tours JavaScript assets.
- Replace the older source-specific promotional-image scenario with an agency-neutral image scenario. No v2 API or crawler changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-tour-browser`: Agency-neutral offer image, label, and preview-state behavior in the unified Tours UI.

## Impact

Only the isolated worktree's unified Tours frontend, its UI tests and preview guide, and the existing `telegram-tour-browser` OpenSpec contract change. Production remains feature-flagged off until the controller merges and deploys this branch.

## Why

The Mini App can look frozen on slow links: its initial paint waits for a third-party SDK, and Tours readiness waits for Maps restoration and a serial asset waterfall. The owner needs visible, honest boot progress and a usable Tours tab as soon as its metadata is ready.

## What Changes

- Render a busy Tours tab and light Maps/Tours skeletons from the initial document, with an independent lightweight shell controller that runs before the deferred Telegram SDK.
- Show connection, login and Tours-loading stages; add a slow-connection message after 12 seconds and a stopped/error state with retry after 30 seconds or a boot failure.
- Dispatch authenticated readiness immediately after `/api/me`; restore the last Maps job independently. Fetch v2 assets concurrently with dependency-safe execution and prefetch Tours metadata after authentication.
- Mark boot milestones locally and verify before/after timings with a controlled throttled preview, plus fallback and retry tests.
- Refresh the project `agc-front` skill with the current API paths, agency-neutral UI, constrained Jalali quotes and boot/preview verification. Preserve its existing integration handoff contract.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-tour-browser`: first-paint boot feedback, bounded retryable readiness, parallel boot work and local timing marks while preserving v1/guest and authenticated data boundaries.
- `agency-framework`: unchanged preservation delta for the shared Tours integration handoff while its maintained skill is updated.

## Impact

Frontend shell HTML/CSS, a small boot state controller, app boot orchestration, Tours gate/controllers/adapter, focused JS tests, an isolated preview check, and `.codex/skills/agc-front/SKILL.md`. No backend authentication bypass, production restart, catalog mutation, merge or deploy. The OpenSpec change stays active until controller approval.

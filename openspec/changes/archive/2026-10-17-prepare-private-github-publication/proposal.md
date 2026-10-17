## Why

The owner approved publishing unchanged history to the private, empty GitHub repository `alireza-sardar/neshan` after reviewing the audit's historical deployment-test identity finding. Future checks must obtain that identity from private configuration rather than a source-code fallback.

## What Changes

- Centralize the two deployment checks' private configuration and signed test identity, requiring `TELEGRAM_DEPLOY_TEST_USER_ID` with clear value-free errors and no hard-coded or legacy fallback.
- Ignore `.worktrees/` and document the repository URL, cloning and runtime-data exclusions.
- Verify with synthetic configuration only, strictly validate/archive, and commit explicit owned paths on main.
- Configure the owner-approved remote and push only main without rewriting history or pushing tags/other branches.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `deployment-operations`: privately configured deployment-test identity and repository/runtime-data separation.

## Impact

Deployment diagnostic scripts, focused tests, `.gitignore`, README and OpenSpec. Existing authentication HMAC/session behavior remains unchanged. Do not read/edit actual bot.env, services, catalogs or var; preserve worker_1's unrelated modified verification file. The controller supplies the private variable using the existing value before future live checks. No live checks, crawl, service restart or deployment. Historical identifying metadata stays as explicitly approved; no history rewrite.

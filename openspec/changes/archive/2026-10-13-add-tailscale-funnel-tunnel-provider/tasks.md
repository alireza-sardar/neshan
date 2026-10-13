## 1. Supervisor

- [x] 1.1 Add validated provider selection, bounded Tailscale DNS lookup and safe atomic URL publication while retaining the Cloudflare default.
- [x] 1.2 Supervise the foreground Funnel readiness, failure/backoff, child exit and unit-stop cleanup without starting a second provider.

## 2. Contract and operations

- [x] 2.1 Confirm bot/menu and public check URL handling is provider-neutral; update only where a concrete assumption exists.
- [x] 2.2 Document both providers, owner setup, ports, unit description, smoke checks and rollback; update the README deployment pointer without editing installed units or secrets.

## 3. Verification and completion

- [x] 3.1 Add focused tests for provider selection, DNS parsing, 0600 permanent publication, denial retry and unchanged Cloudflare command/publication.
- [x] 3.2 Run focused and baseline tests, record results and live Funnel limitations in `verification.md`.
- [x] 3.3 Review the diff and strictly validate the completed change; then use the normal archive/canonical validation and explicit-path commit flow.

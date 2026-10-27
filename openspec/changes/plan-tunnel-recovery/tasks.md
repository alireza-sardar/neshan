## 1. Health and recovery implementation

- [ ] 1.1 Select or add a fixed cheap public health endpoint and implement bounded DNS/HTTPS probes.
- [ ] 1.2 Add provider-child health state, retry-signal correlation, failure thresholds, rate limits and cooldown persistence.
- [ ] 1.3 Implement child-only graceful/forced recovery and retain atomic URL publication and menu update behavior.

## 2. Operations and alerts

- [ ] 2.1 Add safe event records, owner-only alert configuration and alert deduplication without logging private identifiers.
- [ ] 2.2 Update operational documentation for old URLs, recovery state, named Cloudflare Tunnel and Tailscale Funnel decisions, rollback and manual intervention.

## 3. Verification

- [ ] 3.1 Add fake-child tests for NXDOMAIN, HTTPS stall, retry logs, replacement success, rate limiting, cooldown and provider isolation.
- [ ] 3.2 Run focused and baseline tests plus a private loopback fake-health integration test without production restart.
- [ ] 3.3 Strictly validate, review production read-only evidence, synchronize specs and archive after controller approval.

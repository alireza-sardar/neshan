## 1. Health and recovery implementation

- [x] 1.1 Add `GET /healthz` and implement 60-second bounded DNS (3s) and public HTTPS (5s) probes.
- [x] 1.2 Add provider-child health state, retry-signal correlation, failure thresholds, rate limits and cooldown persistence.
- [x] 1.3 Implement child-only graceful/forced recovery and retain atomic URL publication and menu update behavior.

## 2. Operations and alerts

- [x] 2.1 Add safe event records plus disabled-by-default `NESHAN_TUNNEL_ALERT_CHAT_ID` owner alerting and deduplication without logging private identifiers.
- [x] 2.2 Update operational documentation for old URLs, recovery state, named Cloudflare Tunnel and Tailscale Funnel decisions, rollback and manual intervention.

## 3. Verification

- [x] 3.1 Add fake-child tests for NXDOMAIN, HTTPS stall, retry logs, replacement success, rate limiting, cooldown and provider isolation.
- [x] 3.2 Run focused and baseline tests plus a private loopback fake-health integration test without production restart.
- [ ] 3.3 Strictly validate, review production read-only evidence, synchronize specs and archive after controller approval.

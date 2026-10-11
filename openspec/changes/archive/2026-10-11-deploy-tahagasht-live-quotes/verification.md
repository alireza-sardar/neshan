# Deployment verification — 2026-10-11

## Delivered

Runtime commit 6e06935 activated in the existing local checkout through `.venv/bin/python scripts/deploy_telegram_tours.py --max-wait 60`. Mini App restarted at 15:31:01 UTC with zero queued/running Maps jobs; readiness returned in two seconds. No source/archive transfer or full crawl was needed. Existing tunnel (started October 8), operator Chrome and protected external environment file were preserved. No credentials/session values or customer search data were emitted.

Added scripts/check_telegram_quote_deployment.py for scoped signed deployment-test API checks and attached production UI rendering (`--ui-only`); corrected refresh documentation to pooled HTTP. The two deployment-operations delta requirements are complete unchanged preservation blocks; no normative contract changes.

## Actual checks

- `.venv/bin/python -m unittest tests.test_tahagasht_quotes tests.test_telegram_tours tests.test_telegram_controls -q`: 28 tests, OK. An ancillary preflight snippet initially referenced a nonexistent helper; corrected inspection used MiniAppTours and LiveQuotes without upstream requests. Test results were unaffected.
- Python compile/import readiness and `node --check telegram_web/assets/tours.js`: passed. Smoke script py_compile and `git diff --check`: passed.
- Local /api/health: ready=true, worker=true, bot=polling; /api/meta tours_enabled=true. Active job aggregate remained zero.
- Public HTTPS smoke: current catalog 205 offers; guest quote/meta 401, session established, missing CSRF 403, unknown tour 404, supported current Taxim Hill detail. Public tours.js and tours.css hashes match checkout.
- One real date/party request through the deployed authenticated quote route: Tehran origin, October 13–16, two adults/one room, hotel-specific Taxim Hill package. Result partial, one matching hotel, 20 bounded flight choices and 30 room offers; hotel tags matched, hotel/flight prices retain per-booking bases, room count one/nights three, source booking context absent. Elapsed 17.372 seconds. Observed 15:31:26.309631 UTC, expires 15:33:26.309631 UTC. No quote errors; partial status reflects output truncation. Repeated identical request reused cache/observation timestamp; Maps quota unchanged. No booking/payment or source revalidation.
- Production UI attached via configured loopback CDP and BrowserLane: one owned anonymous context, no source quote submissions. Form/date controls rendered; dialog no horizontal overflow at 320/390/1280 pixels; zero page errors, operator tabs preserved. Initial diagnostic compared tabs against browser.contexts[0] after creating another context and failed because context ordering changed; corrected to retain the original context reference. Repeated check passed at 15:32:56 UTC. Only the owned context was closed.
- After quote/UI checks: service active/running, NRestarts=0; memory current 227627008 bytes (217.1 MiB), cgroup peak 303345664 bytes (289.3 MiB), CPUUsageNSec=2243219000 (2.243 CPU seconds since restart). These are service observations across startup/catalog/quote/UI requests, not isolated quote benchmarks or steady-state guarantees.
- Journal aggregate since restart: three entries, zero error-priority entries, zero traceback entries (raw messages not emitted).
- Tunnel active, NRestarts=0, start timestamp unchanged. Refresh timer active, next scheduled October 11 16:18:20 UTC; its future execution was not claimed as verified.

Private sanitized evidence: var/health/telegram-tours/deployment.json and var/health/tahagasht-live-quotes/deployment.json, deployment-ui.json. Existing implementation/source audits are in archive/2026-10-11-tahagasht-live-quotes-and-http/verification.md.

## Limits

One package/date/party probe is not exhaustive. Static/group packages remain unsupported for live quotes; other untagged hotel responses remain partial. Published offers and live source display prices still require agency confirmation. UI smoke renders production controls; prior isolated UI verification exercised submission/results and child ages. No real Telegram phone-client interaction or durability/uptime claim. No rollback was needed.

## OpenSpec completion

Strict change validation and normal archive synchronize the unchanged preservation requirements. Canonical strict validation follows archive; results are recorded below after execution.

- Strict change validation: passed. Normal archive completed, two unchanged deployment requirements synchronized. Canonical strict validation: 26 passed, zero failed.

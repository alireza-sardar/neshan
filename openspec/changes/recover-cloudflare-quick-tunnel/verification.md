# Tunnel recovery verification

Run on 2026-10-27 in the isolated `tunnel-recovery` worktree.  No production
service, tunnel, browser, environment file, or credential was read or changed.

## Local fake-supervisor evidence

`tests.test_telegram_tunnel` uses a local fake Cloudflared child and injected
bounded probe outcomes.  It covered a stale URL followed by NXDOMAIN, an HTTPS
stall, startup grace, retry-only noise while healthy, three recovery attempts
followed by cooldown, private alert disabled/enabled/deduplicated, and successful
replacement publication after a healthy probe.  The fake child was terminated;
the old state file was removed.  `tests.test_telegram_healthz` started an
ephemeral loopback Mini App and verified that unauthenticated `/healthz` returns
only `{"ok": true}`.

Command:

```bash
/home/sapo/Desktop/Finabce/other_projects/neshan/.venv/bin/python -m unittest \
  tests.test_telegram_tunnel tests.test_telegram_healthz -v
```

Result: 16 tests passed in 0.200s.

## Regression and specification checks

```bash
/home/sapo/Desktop/Finabce/other_projects/neshan/.venv/bin/python -m unittest discover -s tests -v
openspec validate recover-cloudflare-quick-tunnel --strict --no-interactive
```

Results: 588 tests passed, 1 skipped, in 39.064s; strict validation passed.

## Deferred production check

The running `neshan-telegram-tunnel` service was deliberately not restarted or
modified.  Controller deployment must restart only that unit, confirm an
externally reachable `/healthz`, then simulate/observe a bounded child failure
under approved operational controls.  The change remains active pending that
controller-approved deployment evidence.

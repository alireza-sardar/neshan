# Verification — 2026-10-13

## Scope and local evidence

- Read-only `tailscale version` reported 1.104.1. `tailscale funnel --help`
  documents a foreground `tailscale funnel <target>` with `--bg` default false.
  No Funnel process was started; owner enablement/operator steps remain outside
  this change.
- Read-only `tailscale status --json` supplied
  `Self.DNSName=sapo-nuc14rvk-b.tailc5f111.ts.net.`. Calling the implemented
  `node_dns_name('tailscale')` stripped the dot and validated
  `sapo-nuc14rvk-b.tailc5f111.ts.net`; local status lookup took 0.008 s,
  with `/proc/self/status` `VmHWM` 21,360 kB for that Python process.
- Tailscale's official Funnel documentation shows the `Available on the
  internet:` banner followed by the node URL and documents public ports
  443/8443/10000. The installed CLI help agrees on foreground behavior. The
  exact serving/denial output on this tailnet was not verified because no
  public tunnel was started.
- `rg` found no `trycloudflare.com` restriction in `telegram_bot.py` or the
  `scripts/check_telegram_*public*.py` checks. `telegram_bot.public_url`
  accepted a synthetic `https://node.tail.ts.net` JSON record in a test.
  The only existing literal `temporary HTTPS tunnel` in the unit generator is
  an installed-unit description template; the requested replacement text is
  documented for the controller, and neither that installed unit nor
  `bot.env` was edited.

## Tests and bounds

- `.venv/bin/python -m unittest tests.test_telegram_tunnel -v`: 9 tests,
  all passed. These cover provider selection, Self DNS validation, 0600 atomic
  JSON publication with `temporary:false`, foreground command and serving
  banner, no premature publication, enablement warning plus 5→10 second
  backoff without provider fallback, cancellation cleanup, and unchanged
  Cloudflare command/publication.
- `.venv/bin/python -m unittest discover -s tests -v`: 437 tests passed,
  1 existing skip; test runtime 41.729 s, wrapper elapsed 43.701 s,
  child-process peak RSS 399,956 kB from `RUSAGE_CHILDREN`. That peak covers
  the full suite, not tunnel idle/runtime memory.
- `.venv/bin/python -m py_compile telegram_tunnel.py
  tests/test_telegram_tunnel.py` and `git diff --check`: passed.
- `openspec validate add-tailscale-funnel-tunnel-provider --type change
  --strict --no-interactive`: valid with all planning artifacts complete.
- No deployed service, systemd unit, protected environment file or Chrome
  process was changed or restarted. No live HTTPS/WebSocket/menu smoke check
  was run; it belongs to the controller's enablement and guarded deployment.

Normal validated archive synchronized one added and two modified requirements
into `deployment-operations` at
`openspec/changes/archive/2026-10-13-add-tailscale-funnel-tunnel-provider`.
`openspec validate --specs --strict --no-interactive` passed 27/27 canonical
specs after archival.

## Delivered scope

Isolated worktree `.worktrees/boot-loading`, branch `boot-loading-indicator`, based on `0ab3b04`. Added static shell feedback and a small independent boot controller before the deferred Telegram SDK (`?64` retained). Tours stays tappable while busy; Map and Tours placeholders use semantic tokens, a transform-only spinner and static reduced-motion ellipsis. Status reports connection/login/Tours, slow after 12 seconds and stopped/error with retry after 30 seconds. Abort/attempt guards ignore abandoned responses. A retry uses the current page when app code has loaded; if the SDK has blocked app execution, reload is necessary.

Ready dispatch follows `/api/me` immediately. Maps restore is independent and keeps Maps submission busy until its prior job state is known. V2 CSS/scripts overlap via preload with ordered execution; successful loads survive retries, and metadata plus the country index prefetch alongside them. Only metadata gates tab readiness; the first search retains the existing result skeleton. Pending tab switches preserve a shared filter hash for the controller handoff. Guest/v1 and disabled-feature states settle explicitly.

`agc-front` now documents the actual endpoint methods/envelopes, feature gate, current generic UI and quote controls, isolated preview guidance and boot verification. Its agency-framework delta is the complete **unchanged** shared handoff requirement, following the installed preservation procedure. No provider registration, projection/schema, backend authentication or live deployment changed.

## Tests and validation

- `node --check` on `boot-shell.js`, `app.js`, `tours-gate.js`, `tours.js`, `unified-tours.js`, `unified-tours-adapter.js`: passed.
- `.venv/bin/python -m unittest tests.test_boot_loading tests.test_unified_tours_ui tests.test_telegram_controls tests.test_telegram_quote_readability -v` (main checkout's interpreter, worktree cwd): 16 passed. Behavioral JS tests cover slow/timeout/error/retry/stale attempts, parallel preload requests and ordered execution, cache reuse/failure retry, ready-before-blocked-Maps-restore, Maps busy preservation, guest/error paths, SDK defer order, metadata reuse and hash preservation.
- `.venv/bin/python -m unittest discover -s tests -v` (same interpreter/cwd): **438 tests, OK (1 skipped), 43.966 seconds**. `test_tahagasht.DOMTests.test_actual_browser_parser` was skipped because `TAHAGASHT_TEST_CDP` was not set; this baseline source-parser check is separate from the completed loopback UI CDP checks.
- Skill creator `quick_validate.py .codex/skills/agc-front`: passed with `.venv/bin/python` and `PYTHONPATH=/usr/lib/python3/dist-packages` for already-installed system PyYAML; no project dependency installed. All **34** local Markdown skill links resolve. Full preservation delta matches canonical text.
- `openspec validate improve-miniapp-boot-readiness --type change --strict --no-interactive`: passed.
- `openspec validate --specs --strict --no-interactive`: **27 passed, 0 failed**, including after the approved archive synchronized the deltas.
- `git diff --check`: passed.

## CDP scope and captures

Used existing operator Chrome at `127.0.0.1:9339`, `BrowserLane`, one owned new tab per check, and closed only that tab. Operator tabs were preserved. No deployed app, service, source crawl or quote/booking request was exercised.

`scripts/check_boot_loading_ui.py --runs 3 --skip-states` measured three cold-cache before/after pairs against a private catalog copy and real v2 HTTP responses. `--runs 0` exercised the saved-timeline UI matrix. Its last run passed with no page errors in 49.65 seconds. Captures in `var/health/boot-loading/`:

- `loading-390-light.png`, `loading-390-dark.png`
- `loading-map-390-light.png`, `loading-map-390-dark.png`
- `loading-reduced-motion-390-light.png`
- `slow-connection-390-dark.png`
- `error-retry-390-light.png`, `timeout-retry-390-light.png`
- `loaded-390-light.png`, `loaded-390-dark.png`
- `loaded-results-390-light.png`, `loaded-results-390-dark.png`
- `guest-390-light.png`, `v1-390-light.png`

Asserted the theme, no horizontal overflow at 390 px, native button clickability despite `aria-disabled`, three initial card skeletons, same-page retry with a single template, actual 30-second abort, guest/v1 path, shared sort restoration through pending Map/Tours navigation and reduced-motion static indication. When the local SDK response was held for 14 seconds, both themes painted at **144 ms** and the loading panel accepted pointer input while `window.Telegram` was absent. Slow text was observed at **12.168 s**, timeout state at **30.311 s**; these are observation times, not fake percentages or exact callback deadlines.

## Controlled before/after timeline

Baseline: `0ab3b04` frontend snapshot with only asset URL prefixes remapped. CDP network conditions: 400 ms latency, 1.5 Mbps download (187500 bytes/s), 75000 bytes/s upload, cache disabled for the owned page, no CPU throttle. SDK is a **30 KB local synthetic shim**, Maps restore is **88515 bytes of synthetic data**; no real identity/job payload is used. Metadata/search responses are real HTTP reads of the private catalog (53143/125766 decoded bytes in the measured workload). These timings are a controlled preview comparison, not live Telegram-user latency or a source/network coverage claim.

| Milestone (median, 3 runs) | Before | After |
| --- | ---: | ---: |
| First paint / contentful paint | 1.176 s | 1.212 s |
| Native/semantic tab activation | 6.042 s | 4.179 s |
| Metadata-ready usable Tours | 7.077 s | 4.179 s |
| First result DOM | 7.493 s | 5.297 s |

First paint is similar in the normal throttled sample because stylesheets dominate the small SDK transfer; the held-SDK check proves paint no longer waits for SDK completion. In one after run local marks recorded auth-ready 2.645 s, assets/meta consumption 4.177 s, tab-usable 4.177 s, Maps restore end 4.506 s and first results 5.296 s. The v2 asset request starts overlap within 50 ms and each meta/country-index request occurs once. Local-only `miniapp:*` marks cover boot, connection/login, shell meta, session/me, auth, assets, tour meta, tab usability, Maps restore, errors and first results.

Benchmark-only driver: 39.44 s wall, 0.77 s Python process CPU, `/proc/self/status` VmHWM 40352 kB. Latest UI-state driver: 0.28 s Python CPU, VmHWM 41572 kB. These measure the Python driver, **not Chrome or server CPU/RSS**. Fixed asset/meta/index prefetch and one owned tab bound this operation; no exhaustive performance guarantee is claimed. Raw timelines/resource paths and state observations remain local in `var/health/boot-loading/{verification,timelines,states}.json` without headers, cookies or payload bodies.

## Preview handoff and pending work

Preview remains at `http://127.0.0.1:8793/#tours`. Server PID at handoff: `3899004`; stop only that preview with `kill 3899004`. Start from this worktree with the main checkout's `.venv/bin/python`:

```sh
.venv/bin/python scripts/serve_boot_loading_preview.py \
  --catalog var/health/boot-loading/catalog-preview.sqlite3 \
  --archive /home/sapo/Desktop/Finabce/other_projects/neshan/var/tahagasht/tahagasht.sqlite3 \
  --baseline-web var/health/boot-loading/baseline/telegram_web --port 8793
```

The worktree has no separate `.venv`; use `/home/sapo/Desktop/Finabce/other_projects/neshan/.venv/bin/python` for that command. The baseline snapshot/private SQLite/captures are ignored and uncommitted. The diagnostic server binds loopback and uses the existing disposable preview session; synthetic cases live only in this standalone preview runner, never production routes. Opening `/` clears the diagnostic case cookie.

The controller approved implementation commit `6cb4c25` after reviewing captures and the timeline. On 2026-10-13, `openspec archive improve-miniapp-boot-readiness --yes` completed the normal validated archive and synchronized the deltas. Strict canonical validation then passed all 27 specs. Merge, deployment and service restart remain with the controller. Real Telegram/filtered-network user latency has not been measured.

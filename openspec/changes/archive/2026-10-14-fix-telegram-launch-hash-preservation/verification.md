# Telegram launch-hash preservation — 2026-10-14

## Incident and preserved hotfix

`6cb4c25` made `boot-shell.js` the first deferred script. Its initial `state.begin()` published a render, calling `select()` and replacing the fragment with `#map` before Telegram SDK `?64` executed. The SDK lost launch parameters, `initData` was empty, `/api/session` was skipped and Telegram users saw the guest/v1 fallback.

Controller hotfix `28b7aa2` guards `history.replaceState` while `/tgWebApp/` matches the fragment. Controller-reported reproduction: original file → initData false, guest shown, unified false; patched → initData true, guest hidden, unified Tours, 20 cards. This follow-up did not reproduce the vulnerable runtime against production or modify any served runtime asset. Its VM regression deliberately removes the guard in memory and confirms that the pre-hotfix behavior fails the same retention assertion.

## Files and audit

- `tests/boot_loading.test.cjs`: actual-shell VM coverage of opaque launch hashes with reordered params and theme-only params; initial render, tabs, keyboard, hashchange, stages, slow/timeout/retry and completion. Asserts zero history writes and exact retention; retains ordinary Map/Tours/shared-filter behavior. Launch data never becomes remembered Tours filter state.
- `scripts/check_telegram_launch_hash_ui.py`: fresh owned-context signed live check, correct nested fragment encoding, real SDK and session flow, API allowlist, one-attempt request budgets, 45-second launch bound, no auth/session seeding or secret-bearing diagnostics. Blocks unrelated APIs, including Maps jobs, saved searches and quote/booking paths. No screenshot/trace/HAR/payload persistence.
- `tests/test_telegram_launch_hash_ui.py`: encoding, unsafe URL rejection, endpoint boundaries, repeated-request budget, failed SDK verification, sanitized failures and closing only owned resources.
- `.codex/skills/agc-front/SKILL.md`: pre-SDK fragment ownership and mandatory authorized signed-launch deployment verification; preview shims/cookie login cannot substitute.
- Canonical `telegram-tour-browser` and capability index: documented launch contract after validated archive.

All application-owned hash writers were located with `rg -n 'replaceState|pushState|location\\.hash\\s*=' telegram_web/assets`:

| Writer | Lifecycle evidence | Finding |
| --- | --- | --- |
| `boot-shell.js:25` select | `index.html:6` precedes SDK at `:7`; shell starts immediately | Early writer; preserved existing `28b7aa2` guard and tested actual caller. |
| `tours.js:150` showTab, initial call `:558` | Gate loads v1 only inside `miniapp-ready` handler (`tours-gate.js:23,38`); SDK precedes app/gate (`index.html:7,9`) | Initial/history and tab/hash handlers execute after SDK. No additional fix. |
| `unified-tours.js:38` updateHash; `:311,318` back/map | Gate loads controller at `tours-gate.js:36`; real initialization requires gateReady (`unified-tours.js:374`). Preview init at `:373` is also dynamically gated. | Post-SDK handlers only; retained normal filter hashes. |
| Authenticated dispatch | `app.js:3` captures SDK WebApp; `:301` posts initData; `:302` reads `/api/me`; `:306` dispatches ready | Other controllers cannot load before SDK through the current shell path. |

## Verification

- `.venv/bin/python -m unittest tests.test_boot_loading tests.test_telegram_launch_hash_ui -v`: **5 passed**, latest run 0.082 seconds. The boot wrapper executes all Node assertions including rejection of pre-hotfix code.
- `.venv/bin/python -m unittest discover -s tests -v`: **474 run in 56.455 seconds; 471 passed, 2 failed, 1 skipped**. Log: `/tmp/neshan-launch-hash-baseline.log` (not committed). The skipped optional Tahagasht attached-DOM check requires `TAHAGASHT_TEST_CDP`; this is not marked passed.
- Both baseline failures reproduce on an **unmodified temporary export of HEAD `28b7aa2`**, with no follow-up files: `test_dalahoo_narratives.NarrativeTests.test_persisted_offers_filter_against_exact_source_locations` (2 vs expected 4) and `test_dalahoo_provider.NormalizationTests.test_persisted_relationships_search_and_provenance` (2 vs expected 3). Fixture departures have aged past query time (e.g. `dalahoo:33612`, departure 2026-10-13, current date 2026-10-14). Both pass with only the shared query clock held at 2026-10-12 in a diagnostic process. No crawler/backend/fixture edits were made. Baseline remains red for these pre-existing time-dependent tests; they are separate follow-up work, not a launch regression.
- Skill helper `quick_validate.py`: project venv lacks its optional PyYAML dependency; rerun with `/usr/bin/python3` passed (`Skill is valid!`). No dependency installed or changed. Project tests used `.venv/bin/python`.
- `git diff --check`: passed.
- `openspec validate fix-telegram-launch-hash-preservation --type change --strict --no-interactive`: passed before archive.
- `openspec archive fix-telegram-launch-hash-preservation --yes`: normal validated sync added one requirement/four scenarios and archived to `openspec/changes/archive/2026-10-14-fix-telegram-launch-hash-preservation/`. The last task describes archive/canonical validation, so it remained unchecked until those operations completed and was then checked in the archived task record.
- `openspec validate --specs --strict --no-interactive`: **28 passed, 0 failed** after synchronization. Existing browser requirements/scenarios retained; capability index updated to 32 requirements/127 scenarios.

## Live signed-launch observation

Command: `.venv/bin/python scripts/check_telegram_launch_hash_ui.py`. Two bounded fresh-context launches passed; latest sanitized report: `var/health/telegram-launch-hash/verification.json` (not committed).

Current public URL was read from `var/telegram/public-url.json`: `https://halifax-checking-schemes-required.trycloudflare.com`. The file currently names this Cloudflare host; the check used it rather than assuming the earlier Tailscale URL. Existing operator Chrome over `http://127.0.0.1:9339`, lane acquired, own new context/page, viewport 390×844, light theme, actual external Telegram SDK, no pre-existing cookies or pre-seeded login. No CSP bypass or SDK substitution.

- SDK initData present: **true** (value never read into report/output).
- `/api/session` login: **200**; guest explicitly hidden: **true**.
- Unified form rendered: **true**; legacy form rendered: **false**.
- Tours visible/ready: **true**; initial real cards: **20**.
- `/api/meta`, `/api/me`, `/api/tours/v2/meta`, `/api/tours/v2/search`: **200** each. Five allowed API calls per launch, one search; SDK/static/image requests excluded from this count. Two launches total, ten allowed API calls. No quotes, bookings, crawls or Maps quota use; unrelated Maps API attempts are blocked before network access.
- All pre-existing operator tabs preserved; only owned context closed. No Chrome/service restart or deploy.
- Latest elapsed **4.21 s**, Python CPU **0.07 s**, Python peak RSS **51,036 KiB**, measured by monotonic/process clocks and `/proc/self/status` VmHWM. Chrome and Playwright-driver memory/CPU are not measured. First run elapsed 6.98 s; initial `getrusage` memory output was replaced with the process-specific `/proc` measurement and is not used as memory evidence.

Scope is one signed deployment-test identity and initial unified search, not all Telegram clients, booking inventory, quote behavior, light/dark polish or production uptime. Prior synthetic boot timelines do not certify Telegram launch authentication. No launch data, signing config, cookies, auth headers, private job contents or user payloads were printed or persisted.

# Private GitHub publication preparation — 2026-10-17

## Scope, audit and owner decision

GitHub `alireza-sardar/neshan` was checked twice read-only with `gh repo view ... --json visibility,isEmpty,defaultBranchRef`: PRIVATE, empty, no default branch yet. Initial local main was `bd7e90d`; no remote or tags existed. Seven other local branches remain outside the authorized push.

The preceding custom redacted history audit examined all eight branch refs, 76 commits and 1,440 historical blobs (29,404,970 blob bytes). Gzip geography was fully decoded in bounded chunks, DOCX XML and PDF text were inspected. No tracked env/SQLite/HAR/var/worktree paths were found. Token/key patterns found only fixture/documentation placeholders. A deployment-test Telegram identity was embedded in `scripts/check_telegram_tours_public.py` from `4ac472f`; the second public checker also had that identity as its process-env fallback. Values are omitted here. The owner explicitly chose to push existing history unchanged and move future diagnostic identity into private configuration. This change does not rewrite history. Pattern scanning is not a proof of absence of every possible sensitive datum; the redacted audit remains under `/tmp/neshan-git-history-audit.json`, not in the repository.

Largest historical blobs: `neshan_data/global-regions.geojson.gz` 6,935,733 bytes (`4ac472f`); `global-countries.geojson.gz` 3,049,458 bytes (`4ac472f`); two `telegram_web/assets/unified-tours-preview.json` versions of 898,364 and 710,581 bytes (`98b7d74`, `2538047`); archived Dalahoo candidate decisions 663,687 bytes (`1d2a808`).

## Delivered behavior and migration

Both deployment checks share `scripts/telegram_deploy_identity.py`. Required private keys are read from the existing protected env file; a positive ASCII decimal `TELEGRAM_DEPLOY_TEST_USER_ID` is required, no legacy process-env or hard-coded ID is consulted. Existing HMAC protocol and the tours check's imported `authentication()` interface are retained. Missing/invalid identity fails before runtime URL-file or network access, with fixed errors that do not expose values.

**Controller action before the next live check:** add `TELEGRAM_DEPLOY_TEST_USER_ID` to `~/.config/neshan-telegram/bot.env` using the existing value. Only the variable name/placeholder is documented. The actual file was neither read nor edited for this change. No live diagnostics, crawls, services, catalog or var access occurred.

`.worktrees/` is ignored; README documents the private remote, SSH/HTTPS cloning and private runtime/env/catalog boundary. Worker_1's modified `openspec/changes/publish-narvan-unified-tours/verification.md` is intentionally left untouched and unstaged.

## Verification

- `.venv/bin/python -m unittest tests.test_telegram_deploy_identity tests.test_telegram_launch_hash_ui -v`: **12 passed**, 0.009 seconds. Fabricated IDs/token only; no private config/API access. Covers parsing, HMAC, both script callers, safe failures, ignored legacy fallback and git-ignore paths without creating runtime files.
- `git check-ignore --no-index .worktrees/example/HEAD var/example.sqlite3 .env .env.production`: all ignored; paths are hypothetical and no runtime files were read or created.
- `git diff --check`: passed.
- `openspec validate prepare-private-github-publication --type change --strict --no-interactive`: passed before archive.
- `.venv/bin/python -m unittest discover -s tests -v`: **530 tests in 35.989 seconds, 529 passed and 1 optional attached-Chrome DOM check skipped**. No failures. Log: `/tmp/neshan-github-baseline.log`. The skipped source observation is not reported as passed; no CDP access was needed or attempted for this change.
- `openspec archive prepare-private-github-publication --yes`: normal validated synchronization modified credential storage, added the repository/runtime-data requirement and archived the change under `2026-10-17-prepare-private-github-publication`. The final archive/canonical task was checked after those operations completed.
- `openspec validate --specs --strict --no-interactive`: **29 passed, 0 failed** after archive. The deployment capability index now matches its actual 10 requirements/25 scenarios, including retained prior scenarios.
- `ssh -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=yes -T git@github.com`: GitHub confirmed successful authentication as the owner; exit 1 is its normal no-shell response. No credentials or keys were printed or changed.

## Authorized publication after the scoped commit

Recheck PRIVATE/empty, add SSH origin `git@github.com:alireza-sardar/neshan.git`, then `git push -u origin main`. No force, tags, branch rewrites or other branch pushes. Verify `git ls-remote origin` and `git ls-remote --symref origin HEAD`, compare main/HEAD to local main, and check tracking/status. Publication necessarily follows this local archived commit; final output reports the resulting remote hash. The controller still owns the unrelated dirty verification file.

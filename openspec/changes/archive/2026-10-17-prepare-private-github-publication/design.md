## Decisions and compatibility

Use one small diagnostic-only module for reading the two required fields from `~/.config/neshan-telegram/bot.env` and building the existing signed initData. Preserve the tours script's public `authentication()` helper so launch/UI diagnostics keep their existing import contract. The public crawler check shares the same loader/signer while retaining its existing operations when explicitly invoked. Neither script runs on import.

Require an ASCII positive decimal `TELEGRAM_DEPLOY_TEST_USER_ID`, accepting surrounding whitespace/quotes in the private environment file. Reject absent, blank, zero, negative or malformed values before any URL-file/network access. Do not consult `MINIAPP_TEST_USER_ID` or add another default. Missing/unreadable config and missing token produce fixed errors naming configuration keys only, never values. Keep the HMAC algorithm, auth_date and Deployment test label unchanged. Tests supply fabricated IDs and a synthetic token through mocked/temporary configuration and never read the actual private file.

Add `.worktrees/` to ignore rules without changing worktree contents. A short Repository note documents SSH/HTTPS clone access, ignored runtime var/catalogs/env and the private configuration variable with a placeholder. Do not stage worker_1's dirty verification file or any worktree/var/database artifacts.

## Publication and resources

Read-only preflight confirmed GitHub PRIVATE/empty and no local remote/tags. The full-history pattern audit covered 76 commits/1,440 blobs across eight branches, including bounded gzip/XML/PDF decoding. It found the hard-coded deployment-test identity introduced in `4ac472f`; the owner explicitly approved keeping existing history. No deployed secret configuration was inspected. New code removes the identity from current source, not from history.

Strictly validate and normally archive before the hygiene commit. Test SSH with bounded batch-mode connection, no prompt or credential output; configure SSH origin if successful, otherwise use the existing authenticated gh HTTPS helper. Recheck private/empty state before push; push only the explicit main ref without force or tags. Verify remote main/HEAD, tracking and local status. Do not alter another branch/worktree. A concurrent main change requires reviewing/auditing its added committed objects before publication.

No production rollback/restart is needed: the change affects explicitly invoked diagnostic tools only. Controller migration is to append the named private variable using the existing value; do not edit bot.env here. Main's history remains recoverable locally and is not rewritten. Configuring/pushing the remote is authorized separately by the owner and follows the local commit.

## Verification

Test loader parsing, signed payload identity/signature with fabricated IDs, clear/redacted failures, missing config, both caller paths failing before live work, and git-ignore behavior without creating var/env/catalog files. Run focused then baseline tests and strict canonical validation after archive. Do not invoke live diagnostic mains or touch CDP. Record actual results, audit limits and publication verification in the handoff.

## Context

The first deferred script is `boot-shell.js`, followed by Telegram SDK `?64`, `app.js` and `tours-gate.js`. Initial boot rendering calls `select()` before SDK execution. Commit `6cb4c25` replaced the launch fragment with `#map`; the SDK lost `tgWebAppData`, `/api/session` was skipped and all users saw guest fallback. Controller hotfix `28b7aa2` skips history replacement whenever the hash contains `tgWebApp`. Controller's isolated signed-launch reproduction reported old: initData false, guest shown, unified false; fixed: initData true, guest hidden, unified Tours with 20 cards. These are controller observations, separately labelled from follow-up measurements.

## Goals / Non-Goals

Protect and verify real Telegram initialization, including pending UI interactions. Preserve hotfix runtime, deferred execution, v1/guest fallback and post-SDK filter hashes. No auth bypass, backend edits, booking/quote, deploy or restart.

## Decisions

1. Test the actual shell in a Node VM with a small DOM/history/clock harness. Exercise initial render, stages, tabs, hashchange, timeout and retry without an SDK. Assert no history writes and exact launch-fragment retention. Retain normal route-hash tests. A pure `tabHash` test alone cannot prove the caller's guard.
2. Add a bounded live checker using `check_telegram_tours_public.authentication()` in memory. A fresh owned context on existing loopback CDP has no pre-existing session. Navigate using correctly outer-encoded Telegram launch parameters and the real SDK; observe session response, nonempty initData, explicit guest-hidden state, unified template and real cards. Do not pre-login or inject an SDK shim.
3. Block unrelated Maps job/saved-search endpoints in the owned context; no private job contents or Maps mutation. Only collect whitelisted HTTP statuses, booleans, counts and resource measurements. Never persist fragments, initData, session cookies, headers or request/response bodies. Sanitize navigation/browser exceptions (they can contain the signed URL). Use no trace/HAR/screenshots or raw page-error logging. Cap launch to 45 seconds, one page/context and one search; close only owned resources.
4. Audit controller hash writers and their gate lifecycle. No early-writer runtime changes unless the audit finds another pre-SDK path. Record source lines and add signed-launch checking to `agc-front` deployment handoff. Preview shims remain useful diagnostics but cannot certify Telegram authentication.

## Risks / Trade-offs

- Shared CDP lane busy → report check pending and retain active change; never replace Chrome.
- Telegram SDK/public network unavailable → sanitized failure and active change; fixture checks do not pass the live requirement.
- Signed identity helper accesses the existing deployment signing configuration internally, solely for the explicitly authorized test; no configuration values are read into artifacts or printed.
- This check covers one authorized test identity and current deployment, not every Telegram client, booking or uptime.

## Migration / Rollback

No production asset changes or new authentication path. The hotfix remains in place. Archive synchronizes the documented requirement. Diagnostic and skill changes can be reverted independently without removing the live hotfix.

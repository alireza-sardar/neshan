## Context

The current synchronous Telegram SDK blocks parsing. `boot()` waits for a last Maps job before dispatching `miniapp-ready`; the gate then waits for CSS and three scripts serially, and the unified controller waits for metadata plus its place-country file. The HTML Tours button is disabled throughout.

## Goals / Non-Goals

**Goals:** Immediate visible and tappable boot UI, truthful stages with bounded waiting/retry, concurrent independent work, and measured readiness at 390 px.

**Non-Goals:** Backend endpoint changes, authentication bypasses, booking/source traffic, deployment, telemetry or changing Maps result/catalog semantics.

## Decisions

- Add a tiny shell controller before the deferred SDK and app scripts. Static HTML contains the spinner/status/skeletons so first paint does not require JavaScript. The shell runs independently of the SDK; its attempt token and abort signal protect against late completions after timeout/retry. Pending Tours taps select its placeholder panel, while Map shows its own placeholder until authentication settles.
- A 12-second timer adds a slow-link message; a 30-second timer stops pending animation and aborts boot data requests. Errors retain a meaningful cause plus a same-page retry. If the SDK itself has prevented `app.js` from executing, retry requires navigation because the deferred execution chain has not started; this is the sole boot fallback to reload.
- Dispatch `miniapp-ready` after `/api/me`, and restore Maps asynchronously with its existing ownership/revision guards. Keep Maps submission busy during that restore so moving it into the background does not admit a conflicting search before its previous job state is known. Restore failures cannot downgrade a successful authenticated Tours boot.
- Preload all v2 scripts concurrently with CSS, then execute scripts in dependency order using the fetched preload responses. Cache successful asset loads and discard failed promises so retries neither duplicate controller listeners nor repeatedly download successful assets.
- Start authenticated v2 meta and the public country index alongside asset loading; the adapter consumes the meta promise. Only metadata gates Tours usability. The country index completes independently and updates any open popular-place panel, and first results keep the existing skeleton/error UI. The gate redispatches ready to an already-loaded controller on retry. Pending tab switching preserves an existing Tours filter hash.
- Keep guest/v1 paths: guest controls settle into the existing launch view; flag-off authenticated v1 loads its metadata and retains its existing results/quote contracts. Disabled Tours has an explicit settled explanation.
- Add local `performance.mark` milestones only. Controlled before/after CDP runs use the same public sanitized offer data and synthetic Maps restore payload, with cold cache, 400 ms latency and 1.5 Mbps download; evidence distinguishes this benchmark from real Telegram user traffic.
- Update the maintained `agc-front` entrypoint rather than creating a duplicate endpoint reference. Its exact endpoint/method and response-envelope summary links the authoritative search contract; its UI checks include current pickers, generic images, offer grouping, quote localization, feature gating and boot readiness. Correct stale branch-specific guidance, preserve provider/source boundaries and distinguish the still provider-specific backend quote routing from the generic frontend. The agency-framework delta re-applies the complete unchanged shared handoff requirement under the installed preservation procedure.

## Risks / Trade-offs

- **Timeout races:** Current-attempt checks and abort signals prevent abandoned responses from clearing a new attempt's UI.
- **Third-party SDK stalls:** Static feedback and shell timers work independently; SDK-deferred app execution may require a reload retry.
- **Asset errors:** Preload before execution avoids running a dependent script after a failed dependency; fulfilled loads survive retries.
- **More concurrent requests:** Only the fixed asset/meta set is parallelized; no crawl, extra pagination or quote request is introduced.

## Migration Plan

Review isolated preview and active OpenSpec change first. Controller approval precedes archive, merge and deployment. Reverting the branch change restores the previous client boot; backend contracts remain unchanged.

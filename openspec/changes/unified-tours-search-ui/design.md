## Context

The main checkout serves `telegram_web/` live. Backend change `unified-offer-search-v2` is in progress in the shared checkout; this branch is cut from `main` and may only provide a frontend preview. Catalog fixtures must come from read-only, currently eligible bundles; absent normalized facts remain null. The mock follows the backend order's v2 shapes, while exact backend field details remain provisional.

## Goals / Non-Goals

**Goals:** An owner-reviewable RTL mobile preview; one multi-agency search; an adapter switch to real v2 endpoints; accessible and responsive core states; no main-checkout served-file edits.

**Non-Goals:** Backend routes, crawler changes, deployment, merge, service restart, real booking or fabricated inventory.

## Decisions

- Edit the worktree's existing Tours section and vanilla JS only. `?preview=1` selects local mock responses; removing it selects authenticated v2 requests through the same adapter. This preserves the Maps/Tours shell while keeping the preview self-contained.
- Generate a small sanitized JSON fixture from a read-only SQLite connection, `current_bundle` and offer ownership. Fixture generation is an explicit offline script; no raw payload/source archives are emitted. Include response-state presets separately from offer facts.
- Keep UI filter state as a bounded JSON hash payload. Search requests use the contract's snake-case body and cursor. Normalized display helpers use Persian digits and no FX conversion. Source strings are inserted as text, never HTML.
- Render cards incrementally to a max of 20 per mock page; debounce/cancel places requests; use IntersectionObserver plus a button for next pages. Keep details in the existing dialog.
- Use app semantic color tokens, with Telegram themeParams overriding light/dark token values and `prefers-color-scheme` fallback. Validate contrast and widths in attached Chrome; no new framework or dependencies.

## Risks / Trade-offs

- Backend response shape is unfinished: adapter may need a narrow mapping when finalized. Record gaps and do not alter backend.
- A 60-offer fixture is a bounded catalog snapshot, not current inventory; show a preview label and generation time.
- The CDP lane may be busy. If so, retain the change active and report pending visual checks without starting another Chrome.

## Migration Plan

Owner reviews the isolated loopback preview and screenshots. After the backend contract stabilizes, revalidate shape, switch the adapter to real endpoints, rerun tests/CDP checks, then obtain separate approval for merge/deploy. Rollback is discarding this worktree branch; main remains untouched.

## Open Questions

The in-progress backend returns `{items,catalog_version}` for places while the work order describes an array. The adapter accepts either form, but the contract must choose one. Contextual facets omit zero-count options and availability facet counts, so the final backend needs an option inventory and availability counts to satisfy the always-visible options design. Detail itinerary/hotel/service, image/freshness and warning/error envelopes need documented examples; the UI tolerates the observed working forms. The app boot currently gates Tours on the v1 `tours_enabled` flag; final rollout needs a v2 readiness gate after projection backfill. Quote form constraints and authentication handoff remain outside the v2 search contract, so submission is disabled in the preview.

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
- Keep the full search form in normal document flow and display a separate sticky summary (at most 56 px) only after scrolling past it. Quick chips may stay under that bar. This avoids a tall sticky form covering results. The review found the old screen capture harness did not reset the scheme before every named screenshot; force and assert each capture's mode.
- Replace native date inputs with a dependency-free Jalali month grid. Calendar calculations are isolated in pure helpers, with Saturday-first columns, quick ranges and ISO state output. Use the displayed range button to reopen the sheet.
- Group results only when agency, normalized tour title, origin, route, duration, price, hotel, transport, meal, availability, and other offer facts match after excluding date/offer identifiers. Dalahoo assigns separate source tour IDs to repeat cinema departures, so the display group may span those IDs while remaining within the same agency and evidenced tour identity; the detail picker fetches the selected source tour's own detail. Do not group any changed origin, price or hotel. Keep backend offer records separate. Map `other` trip kind to «برنامهٔ تفریحی» for cards; this is a presentation label, not a data rewrite.
- Show unknown availability and transport only as compact unknown chips when relevant; never infer them. Deduplicate display route nodes against the meeting point without changing the source data. Render service text without leading list markers and with Persian display digits.
- Place preview-only state controls in a floating development panel, absent without `?preview=1`.

## Risks / Trade-offs

- Backend response shape is unfinished: adapter may need a narrow mapping when finalized. Record gaps and do not alter backend.
- A 60-offer fixture is a bounded catalog snapshot, not current inventory; show a preview label and generation time.
- The CDP lane may be busy. If so, retain the change active and report pending visual checks without starting another Chrome.

## Migration Plan

Owner reviews the isolated loopback preview and screenshots. After the backend contract stabilizes, revalidate shape, switch the adapter to real endpoints, rerun tests/CDP checks, then obtain separate approval for merge/deploy. Rollback is discarding this worktree branch; main remains untouched.

## Open Questions

The in-progress backend returns `{items,catalog_version}` for places while the work order describes an array. The adapter accepts either form, but the contract must choose one. Contextual facets omit zero-count options and availability facet counts, so the final backend needs an option inventory and availability counts to satisfy the always-visible options design. Detail itinerary/hotel/service, image/freshness and warning/error envelopes need documented examples; the UI tolerates the observed working forms. The app boot currently gates Tours on the v1 `tours_enabled` flag; final rollout needs a v2 readiness gate after projection backfill. Quote form constraints and authentication handoff remain outside the v2 search contract, so submission is disabled in the preview.

## Context

The main checkout serves `telegram_web/` live. The backend v2 and Persian agency-name changes are committed on main; this worktree branch is rebased onto them and remains an isolated frontend preview. Catalog fixtures must come from read-only, currently eligible bundles; absent normalized facts remain null.

## Goals / Non-Goals

**Goals:** An owner-reviewable RTL mobile preview; one multi-agency search; an adapter switch to real v2 endpoints; accessible and responsive core states; no main-checkout served-file edits.

**Non-Goals:** Backend routes, crawler changes, deployment, merge, service restart, real booking or fabricated inventory.

## Decisions

- Edit the worktree's existing Tours section and vanilla JS only. `?preview=1` selects local mock responses; removing it selects authenticated v2 requests through the same adapter. This preserves the Maps/Tours shell while keeping the preview self-contained.
- Generate a small sanitized JSON fixture by calling the committed v2 query service against its read-only SQLite connection. The script retains public offer fields and the detail fields the UI consumes; no raw bundle payload or source archives are emitted. Include response-state presets separately from offer facts.
- Keep UI filter state as a bounded JSON hash payload. Search requests use the contract's snake-case body and cursor. Normalized display helpers use Persian digits and no FX conversion. Source strings are inserted as text, never HTML.
- Render cards incrementally to the backend page limit; debounce/cancel places requests; use IntersectionObserver plus a button for next pages. Keep details in the existing dialog.
- Use app semantic color tokens, with Telegram themeParams overriding light/dark token values and `prefers-color-scheme` fallback. Validate contrast and widths in attached Chrome; no new framework or dependencies.
- Keep the full search form in normal document flow and display a separate sticky summary (at most 56 px) only after scrolling past it. Quick chips may stay under that bar. This avoids a tall sticky form covering results. The review found the old screen capture harness did not reset the scheme before every named screenshot; force and assert each capture's mode.
- Replace native date inputs with a dependency-free Jalali month grid. Calendar calculations are isolated in pure helpers, with Saturday-first columns, quick ranges and ISO state output. Use the displayed range button to reopen the sheet.
- Group results only when agency, tour ID, normalized tour title, origin, route, duration, price, hotel, transport, meal, availability, and other offer facts match after excluding date/offer identifiers. Dalahoo assigns separate source tour IDs to some repeat cinema departures; those remain separate cards because the contract treats them as separate tours. Do not group any changed origin, price or hotel. Keep backend offer records separate. Map `other` trip kind to «برنامهٔ تفریحی» for cards; this is a presentation label, not a data rewrite.
- Show unknown availability and transport only as compact unknown chips when relevant; never infer them. Deduplicate display route nodes against the meeting point without changing the source data. Render service text without leading list markers and with Persian display digits.
- Place preview-only state controls in a floating development panel, absent without `?preview=1`.
- Normal preview viewing uses the real v2 HTTP adapter. The `?preview=1` branch is retained for deterministic test states only; fixture generation must consume real v2 response shapes and sanitize public fields. The local runner invokes the unchanged `telegram_app.create_app` with a disposable state directory and synthetic session cookie, limited to 127.0.0.1, rather than changing production authentication. It serves the worktree assets and reads the main catalog through the backend's read-only SQLite URI. No production token or user session is read.
- V2 `places` uses `{items,catalog_version}`. Facets are contextual and currently sparse: merge a stable option inventory from meta and all known enum choices with live counts, setting 0 only when the backend's omission semantically means zero. Availability counts are absent from the committed response, so show an unmeasured count indicator rather than inventing a number until the contract is extended.
- The current real `/places` path raises `AttributeError` when a gazetteer entry has `country_code: null` and parent lookup calls `.lower()`. Keep a bounded autocomplete fallback from real meta destination facets when that request fails, with no invented parent or alias matches. Report the backend defect for worker_1; do not patch its handler in this branch.
- If a concurrent backend worker rebuilds the shared catalog to an incompatible projection version, take a SQLite backup from the original database opened read-only into ignored worktree health data, rebuild only that disposable copy with the committed v2 projection, and serve the copy read-only. Report its snapshot time and size. Never change the shared catalog or import the worker's uncommitted backend files.
- Preserve the backend's normalized `applied` filters, opaque `next_cursor`, `catalog_version`, code-based warning/409 responses, `preselected_offer_id`, `matching_offer_ids`, and `matches_filters`. Display order and price sort come from the backend; the UI must never resort incomparable amounts locally. Detail quote configuration comes from the existing v1 Tahagasht detail endpoint only when the selected v2 offer advertises `live_quote`; quote submission uses the unchanged authenticated v1 quote route.
- Replace short detail `select` controls with full-width radio cards. Advanced filters use buttons with `aria-pressed` and a selected SVG check. Dock the collapsed dev trigger outside the card column and reserve footer clearance in the calendar.
- Use «سفر بعدی از همین‌جا شروع می‌شه!» as the preview hero. Keep numeric night inputs and labels unchanged; give the minimum and maximum fields separate Persian-digit placeholders, «مثلاً ۱» and «مثلاً ۱۲». Placeholder copy is illustrative and never submitted as a value.
- Show an offer image only when a URL exists and the v2 image does not explicitly carry `generic: true`. Bound its 16:9 thumbnail to 140 px tall with lazy loading and reserved aspect ratio. The missing `generic` flag remains compatible with the current backend.
- Compare the facts shown in detail offer choices. When multiple returned offers have the same visible date, price kind/amount and other available distinctions, show one choice with a note that the agency's options require inquiry. Preserve every backend offer in memory; render separate choices once the backend exposes distinguishing facts. Use «استعلام آنی» for the quote section.

## Risks / Trade-offs

- The committed backend has live contract gaps in places and facets. Record gaps and do not alter backend in this branch.
- The 58-offer fixture is a bounded catalog snapshot for tests only. Normal preview uses live local backend responses.
- The CDP lane may be busy. If so, retain the change active and report pending visual checks without starting another Chrome.

## Migration Plan

Owner reviews the isolated loopback preview and screenshots. After the backend contract gaps are fixed, revalidate shape and rerun tests/CDP checks, then obtain separate approval for merge/deploy. Rollback is discarding this worktree branch; main remains untouched.

## Open Questions

Committed v2 places uses `{items,catalog_version}`; the handler currently returns 500 for `country_code: null` entries. Contextual facets still omit zero-count options and availability counts; the UI can synthesize known zero option counts from an inventory, but an availability count remains unknown and needs a backend field. Many current Tahagasht offers have `date.kind: null` and no start date; the UI treats their timing as unknown rather than inventing an on-request state. Final rollout still needs a v2 readiness gate after projection backfill. Quote configuration remains in v1 detail; the preview bridges it only for quote-capable offers, but a future v2 quote configuration field would remove that extra request.

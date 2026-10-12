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
- V2 `places` uses `{items,catalog_version}`. The committed follow-up fixes the null-country failure. Contextual facets now retain zero-count options and availability counts; use those live counts and keep a bounded autocomplete fallback only for an actual 5xx response.
- If a concurrent backend worker rebuilds the shared catalog to an incompatible projection version, take a SQLite backup from the original database opened read-only into ignored worktree health data, rebuild only that disposable copy with the committed v2 projection, and serve the copy read-only. Report its snapshot time and size. Never change the shared catalog or import the worker's uncommitted backend files.
- Preserve the backend's normalized `applied` filters, opaque `next_cursor`, `catalog_version`, code-based warning/409 responses, `preselected_offer_id`, `matching_offer_ids`, and `matches_filters`. Display order and price sort come from the backend; the UI must never resort incomparable amounts locally. Detail offer `quote_inputs` are authoritative for supported form origins/defaults/constraints; quote submission uses the unchanged authenticated v1 quote route.
- Replace short detail `select` controls with full-width radio cards. Advanced filters use buttons with `aria-pressed` and a selected SVG check. Dock the collapsed dev trigger outside the card column and reserve footer clearance in the calendar.
- Use «سفر بعدی از همین‌جا شروع می‌شه!» as the preview hero. Keep numeric night inputs and labels unchanged; give the minimum and maximum fields separate Persian-digit placeholders, «مثلاً ۱» and «مثلاً ۱۲». Placeholder copy is illustrative and never submitted as a value.
- Tahagasht cards never display the repeated promotional image, regardless of URL or `generic` metadata. Other agencies show an image only when a URL exists and it is not explicitly generic; bound its 16:9 thumbnail to 140 px tall with lazy loading and reserved aspect ratio.
- Compare the facts shown in detail offer choices. When multiple returned offers have the same visible date, price kind/amount and other available distinctions, show one choice with a note that the agency's options require inquiry. Preserve every backend offer in memory; render separate choices once the backend exposes distinguishing facts. Use «استعلام آنی» for the quote section.
- Format an offset-bearing quote `expires_at` instant as a Jalali weekday/day/month/year and 24-hour clock in `Asia/Tehran`, explicitly naming Tehran; do not print raw ISO timestamps or a value that cannot be parsed. Keep the quote's expiry meaning in the label.
- After rebasing onto the committed backend follow-up, refresh only the ignored private SQLite snapshot and reconnect the isolated server. Consume offer-owned `quote_inputs` when provided by detail, while retaining the established quote route; reconcile places/facets and offer distinctions against real v2 responses before the next screenshots.
- The backend now defaults v2 routes off. Set its existing `create_app(tours_v2_enabled=True)` option only in the separate loopback preview runner, leaving the production default and deployed service untouched; cover the runner option in its test.
- Use the `/api/me.features.tours_v2_enabled` value in the `miniapp-ready` event to choose one Tours template and one script path. Load the unchanged v1 markup and `tours.js` by default; only load the unified CSS/core/adapter/UI after an authenticated enabled bootstrap. `?preview=1` selects mock data only within an already enabled v2 UI and cannot override the flag. A second loopback preview process with v2 disabled supplies the v1 screenshot.
- Refresh the ignored private SQLite copy from the shared catalog opened read-only, then run `scripts/rebuild_tour_search.py --catalog` on that private copy alone for `offer-search-4`. The shared catalog and deployed service remain untouched.
- Use real `/places` item/parent fields and live zero-count/availability facets. Keep the bounded meta fallback only for an actual server failure. Treat `date.kind=unknown` as “تاریخ نامشخص” and a compact “؟ تاریخ” chip, distinct from on-request dates. Suppress `image.generic` for every agency.
- Group list rows by agency, tour and all non-date displayed offer facts. Identical rows become one card; genuinely different dates contribute to the “تاریخ دیگر” count, while different price, origin or hotel remain separate. A backend detail choice's `offer_ids` covers its repeated source rows, so do not reinsert those rows as extra choices.
- Map 503 `projection_rebuild_needed` to a recoverable “در حال به‌روزرسانی نتایج” message with retry; keep unrelated network/server errors distinct.
- Parse ISO calendar dates strictly before formatting or serializing filter state; do not let JavaScript `Date` roll impossible dates into another month. Derive displayed Jalali day/month/year from validated calendar parts and provide a strict Jalali-to-ISO inverse that verifies its round trip, including leap Esfand. Isolate the compact summary's date segment in a bidi element so adjacent separators and filter counts cannot visually merge with the day. Keep the optional date note only when a range exists; the default checkbox already explains on-request dates.

## Risks / Trade-offs

- The backend follow-up resolves the previously recorded places and facet gaps. Keep source-unknown facts explicit and do not alter backend in this branch.
- The 58-offer fixture is a bounded catalog snapshot for tests only. Normal preview uses live local backend responses.
- The CDP lane may be busy. If so, retain the change active and report pending visual checks without starting another Chrome.
- The real hash sample uses `2099-01-01` as a bounded test constraint, which correctly converts to ۱۲ دی ۱۴۷۷. The observed “۱۲۰” is a compact RTL presentation ambiguity, not an ISO/Jalali conversion overflow; regression checks cover both the text value and screenshot rendering.

## Migration Plan

Owner reviews the isolated loopback preview and screenshots. A separate owner decision is needed for merge/deploy after the active change is complete. Rollback is discarding this worktree branch; main remains untouched.

## Open Questions

Many current Tahagasht offers explicitly have `date.kind: unknown` and no start date; the UI labels their timing as unknown rather than inventing an on-request state. Production rollout remains separately gated by `TELEGRAM_TOURS_V2_ENABLED` and requires catalog projection readiness and owner approval. Quote form dates still use native date inputs; the search date-range control is Jalali.

## 1. Projection and card semantics

- [x] 1.1 Replace the provisional family fallback with normalized-product card identity and retain explicit dynamic package families by exact route and stay length.
- [x] 1.2 Materialize safe accommodation, room/board, transport, price and observation relationship facts in projection `offer-search-11` with compatible migration/rebuild behavior.
- [x] 1.3 Aggregate filtered card summaries and representative minimum prices without cross-offer borrowing; preserve fair agency ranking and cursors.

## 2. Bounded options API

- [x] 2.1 Add validated option request/response models and the authenticated CSRF-protected v2 options route.
- [x] 2.2 Implement date-first and hotel-first contextual axes, exact relationship filters, sorting, 20-row pagination and request/version-bound cursors.
- [x] 2.3 Return exact selected-offer price components, transport, availability, observation and public source facts within a bounded response.

## 3. Shared Mini App component

- [x] 3.1 Render compact card date/hotel/star/matched-option summaries and a source-owned representative thumbnail.
- [x] 3.2 Build the RTL progressive date strip, lazy hotel/rate list, sort/filter controls, hotel-first path, compatibility reset notice and loading/empty/error states.
- [x] 3.3 Render the exact offer summary and sticky source CTA; retain product/date/hotel/direction state in the hash and preserve simple/live-quote paths.
- [x] 3.4 Keep the runtime component agency-neutral and update `$agc-front`/`$agc-init` handoff documentation.

## 4. Verification

- [x] 4.1 Add projection/API tests for fixed and dynamic cards, relationship fidelity, reverse lookup, pagination/cursor bounds, price labels and mixed currencies.
- [x] 4.2 Add JavaScript tests for compact summaries, dependent selection, lazy paging, hash state and accessibility labels.
- [x] 4.3 Rebuild the private catalog, run focused and baseline suites, and strictly validate the active change and canonical specs.
- [x] 4.4 Run the owned parked CDP preview in light/dark at mobile widths for Alibaba package/group and existing agencies; record top-20 mix, largest-card endpoint latency/payload and process resources.
- [x] 4.5 Commit on `alibaba-crawler` without merge, deployment, service restart or production catalog changes; keep the change active for owner approval.

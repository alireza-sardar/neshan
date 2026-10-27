## 1. Projection and card semantics

- [x] 1.1 Replace the provisional family fallback with normalized-product card identity and retain explicit dynamic package families by exact route and stay length.
- [x] 1.2 Materialize safe accommodation, room/board, transport, price and observation relationship facts in projection `offer-search-12` with compatible migration/rebuild behavior.
- [x] 1.3 Aggregate filtered card summaries and representative minimum prices without cross-offer borrowing; preserve fair agency ranking and cursors.

## 2. Bounded options API

- [x] 2.1 Add validated option request/response models and the authenticated CSRF-protected v2 options route.
- [x] 2.2 Implement date-first and hotel-first contextual axes, exact relationship filters, sorting, 20-row pagination and request/version-bound cursors.
- [x] 2.3 Return exact selected-offer price components, transport, availability, observation and public source facts within a bounded response.

## 3. Shared Mini App component

- [x] 3.1 Render compact card date/hotel/star/matched-option summaries and a source-owned representative thumbnail.
- [x] 3.2 Build the RTL progressive date strip, lazy hotel/rate list, sort/filter controls, hotel-first path, compatibility reset notice and loading/empty/error states.
- [x] 3.3 Render the exact cached offer summary and sticky source CTA; retain product/date/hotel/direction state in the hash and preserve simple-detail paths.
- [x] 3.4 Keep the runtime component agency-neutral and update `$agc-front`/`$agc-init` handoff documentation.

## 4. Verification

- [x] 4.1 Add projection/API tests for fixed and dynamic cards, relationship fidelity, reverse lookup, pagination/cursor bounds, price labels and mixed currencies.
- [x] 4.2 Add JavaScript tests for compact summaries, dependent selection, lazy paging, hash state and accessibility labels.
- [x] 4.3 Rebuild the private catalog, run focused and baseline suites, and strictly validate the active change and canonical specs.
- [x] 4.4 Run the owned parked CDP preview in light/dark at mobile widths for Alibaba package/group and existing agencies; record top-20 mix, largest-card endpoint latency/payload and process resources.
- [x] 4.5 Commit on `alibaba-crawler` without merge, deployment, service restart or production catalog changes; keep the change active for owner approval.

## 5. Traveler party calculator follow-up

- [x] 5.1 Preserve Alibaba traveler bed, occupancy and fixed-party constraints with field-level provenance and fixture tests.
- [x] 5.2 Project bounded normalized traveler price lines and return the selected date/accommodation party model with coherent capacity.
- [x] 5.3 Add the agency-neutral steppers, mixed-currency totals, start price, breakdown, adult/capacity validation and fixed-party disabled state.
- [x] 5.4 Reproduce the five owner-verified Vietnam totals and cover the shared calculator against every enabled agency fixture with eligible traveler lines.
- [x] 5.5 Rebuild the private projection, run focused/baseline tests and strict validation, and capture parked light/dark Vietnam calculator screenshots.
- [x] 5.6 Commit on `alibaba-crawler`; keep the change active and stop before merge or deployment.

## 6. Cached-only Mini App interactions

- [x] 6.1 Specify the periodic-crawl/catalog boundary and remove live source quotation from both Mini App Tours renderers while retaining observed time and source confirmation.
- [x] 6.2 Add regression checks that runtime Tours assets contain no quote submission path and that option/party behavior is served entirely from cached projection data.
- [x] 6.3 Run focused and baseline tests plus strict OpenSpec validation; commit on `alibaba-crawler` without merge or deployment.

## 7. Hundred-thousand-offer projection performance

- [x] 7.1 Record the pre-change 48k/100k search and largest-card option timings and identify the full-family aggregation/sort bottlenecks.
- [x] 7.2 Add version-bumped precomputed card aggregates and an indexed offer/date/accommodation option table with transactional rebuild behavior.
- [x] 7.3 Route common search summaries and option-axis paging through the materialized tables without changing filter, relationship, freshness or agency-fair semantics.
- [x] 7.4 Add migration, query-plan and semantic regression tests, then benchmark at least 100,000 offers against search <1 s and option page <300 ms.
- [x] 7.5 Run focused and baseline tests plus strict validation, commit on `alibaba-crawler`, and keep the change active without merge or deployment.

## 8. Controller option-card polish

- [x] 8.1 Constrain and lock the mobile detail sheet, remove horizontal overflow, and make viewport screenshots deterministic at 320/390 pixels.
- [x] 8.2 Split date/hotel summary chips, omit zero-star ranges and redundant duration/matched-option copy.
- [x] 8.3 Localize board codes, suppress empty transport sections, and compact the sticky price/CTA layout.
- [x] 8.4 Add shared UI regression tests and refresh the required light/dark parked-CDP captures.
- [x] 8.5 Re-run the projection benchmark, explain the fair-ranking mix, run focused/baseline validation, and commit without merge or deployment.

## 9. Calculator viewport regression

- [x] 9.1 Capture the calculator as a viewport, constrain every calculator child to the dialog inline size, and assert exact root width equality at 320/390 pixels in light and dark.
- [x] 9.2 Refresh calculator screenshots, run UI and strict OpenSpec checks, and commit without merge or deployment.

## 10. Date-axis and sheet polish

- [x] 10.1 Render month years without numeric grouping and omit the current Jalali year.
- [x] 10.2 Return and render the owned representative display price for each date, including indicative fixed-party amounts.
- [x] 10.3 Remove nested vertical scrolling, assert root width equality before every capture, refresh screenshots, and run focused/baseline validation.

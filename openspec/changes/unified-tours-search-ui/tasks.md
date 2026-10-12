## 1. Data and adapter

- [x] 1.1 Generate a small sanitized v2-shaped fixture from read-only currently eligible Tahagasht/Dalahoo catalog bundles; include required state presets.
- [x] 1.2 Implement a swappable mock/real v2 adapter and test request/response, pagination and 409 behavior.

## 2. Frontend

- [x] 2.1 Build mobile-first RTL search header, quick chips, agency checklist and advanced-filter sheet with contextual counts.
- [x] 2.2 Build offer cards, truthful unknown/price/date labels, warnings, empty/error/loading/pagination states and details with offer picker.
- [x] 2.3 Add URL-hash restoration, Telegram BackButton behavior, theme tokens and accessible controls.

## 3. Preview acceptance

- [x] 3.1 Add focused frontend/fixture tests and run project baseline.
- [x] 3.2 Run isolated preview server and inspect 320/390/1280 light/dark states through attached operator Chrome, retaining screenshots and measured accessibility/contrast notes.
- [x] 3.3 Validate OpenSpec strictly, record contract gaps/results, and commit only the isolated UI branch; keep change active pending owner approval/backend finalization.

## 4. Controller review round 1

- [x] 4.1 Fix compact mobile search, blank/clipped results and deterministic theme; add capture assertions.
- [x] 4.2 Replace native dates with a tested Jalali range sheet and ISO conversion.
- [x] 4.3 Correct route, duration, transport, agency, trip-kind, availability and same-tour departure card presentation.
- [x] 4.4 Refine filter chips, close icons, detail service/hotel/offer presentation and move preview selector into a development panel.
- [x] 4.5 Rerun focused and baseline tests, strict validation and the complete named screenshot set; commit only this worktree branch while keeping the preview server running.

## 5. Real backend integration and controller review round 2

- [x] 5.1 Rebase onto committed backend; compare and test real meta, places, search, detail, warning, cursor and 409 shapes. Regenerate sanitized fixtures from real v2 responses.
- [x] 5.2 Run the unchanged worktree backend on loopback with a disposable synthetic local session and the catalog read-only; test the preview-only session mechanism.
- [x] 5.3 Switch normal UI to real v2, preserve unknown Dalahoo location and Tahagasht price facts, and conditionally connect the existing Tahagasht quote workflow.
- [x] 5.4 Replace detail select with radio cards, facet checkbox squares with pill toggles, dock the dev panel, and clear the calendar footer.
- [x] 5.5 Run focused/baseline tests, strict OpenSpec validation, real-data CDP captures in an owned tab, record measurements/gaps, and commit the isolated branch. Keep this change active.

## 6. Preview copy refinement

- [x] 6.1 Update the hero and distinct minimum/maximum night placeholders in the isolated worktree.
- [x] 6.2 Verify the rendered copy and unchanged empty filter values, run focused checks and strict OpenSpec validation, and commit on the preview branch while leaving the change active.

## 7. Controller review round 3

- [x] 7.1 Limit card images to evidenced compact thumbnails and omit generic images.
- [x] 7.2 Collapse visually identical detail choices with a truthful inquiry note; use «استعلام آنی» wording.
- [x] 7.3 Run focused and baseline verification, strict OpenSpec validation, and visual checks on the isolated preview.
- [x] 7.4 After the backend follow-up is committed to main, rebase this branch, refresh its private catalog snapshot, rerun the relevant checks and recapture real-data screenshots. Keep the preview server running and the OpenSpec change active.

## 8. Owner quote and image refinements

- [x] 8.1 Omit Tahagasht card images and render quote expiry as a readable Jalali date/time labelled Tehran.
- [x] 8.2 Reconcile the committed v2 follow-up fields, including offer-owned quote inputs, places, facets and distinct detail choices, without backend edits.
- [x] 8.3 Add focused checks for expiry formatting and image policy, then run the baseline, strict OpenSpec validation and real-data CDP screenshot set. Commit only this branch and keep the preview server running.

## 9. Final backend contract and feature gate

- [x] 9.1 Rebase onto `4d097ea`; copy the shared catalog read-only and rebuild only the ignored private copy to `offer-search-4`.
- [x] 9.2 Restore exact v1 Tours markup/controller as the flag-off path and initialize the unified UI only when the authenticated bootstrap flag is true; test both paths.
- [x] 9.3 Reconcile unknown dates, API facets/places, generic images, consolidated detail choices, repeated search rows and `projection_rebuild_needed` recovery.
- [x] 9.4 Refresh bounded real-response fixtures, run focused and baseline tests plus strict OpenSpec validation, capture the full CDP set including flag-off v1, and record measured scope.
- [x] 9.5 Commit on `unified-tours-ui`, keep this OpenSpec change active and the enabled preview server running, and give the controller a reviewed merge/deploy/rollback runbook without deploying.

## 10. Date-boundary and compact-summary review

- [x] 10.1 Validate and round-trip ISO/Jalali dates, reject impossible restored or calendar dates, and isolate the compact summary date from adjacent RTL text.
- [x] 10.2 Remove the duplicate empty-date helper while retaining selected-range feedback; add boundary/leap/invalid-state tests.
- [x] 10.3 Re-shoot affected preview screenshots through an owned CDP tab, run focused and baseline tests plus strict OpenSpec validation, then commit only the worktree branch. Keep preview and change active.

## 11. Discoverable location pickers

- [x] 11.1 Generate and verify a bounded public place-country index from the canonical gazetteer for truthful popular grouping.
- [x] 11.2 Implement accessible destination and origin pickers, immediate popular panels, typed search/no-result feedback, removable chips and the full searchable sheet.
- [x] 11.3 Exercise keyboard, outside-tap, counts, grouping, exact IDs and restored state in focused tests and CDP; capture the three requested screenshots in both required themes.
- [x] 11.4 Run the project baseline and strict OpenSpec validation, record scope, commit only the UI worktree branch, and leave the preview running with this change active.

## 12. Controller picker review

- [x] 12.1 Rebase the isolated branch onto `d7d0df2`, refresh only the private catalog copy and projection, and confirm the real `/places` parent for «استانبول».
- [x] 12.2 Replace the nested popular-group scrollers with one bounded list and sticky headings, landing on complete rows at short heights; give both picker fields one 2 px focus ring and matching in-field labelled icon buttons.
- [x] 12.3 Re-shoot the three destination screenshots, verify scrolling/rows, themes and parent text through owned CDP, run focused/baseline tests and strict OpenSpec, then commit only the UI worktree branch while leaving the preview running and change active.

## 13. Reviewed backend place options

- [x] 13.1 Rebase onto `6f12af8`, restart only the 8790 preview on its unchanged private catalog, and verify no projection rebuild is required.
- [x] 13.2 Add an owned-CDP assertion that the popular list retains «استانبول · شهر» but omits the Latin `Istanbul · استان` duplicate; re-shoot destination-open light/dark, destination-typing, default light and mixed-agency light.
- [x] 13.3 Run relevant tests and strict OpenSpec validation, record measured scope, and commit only the isolated branch while leaving the preview and change active.

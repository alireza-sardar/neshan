## Why

The current Tours tab presents Tahagasht-only product cards and cannot explain offer-level matches across agencies. The backend is defining unified v2 search; the owner needs a mobile-first, reviewable preview before any live app change.

## What Changes

- Build an isolated multi-agency Tours frontend with destination autocomplete, agency and trip-kind filters, advanced facets, explainable offer cards, details, pagination and honest unknown/error states.
- Connect the preview to the committed offer-level v2 endpoints, retaining sanitized mocks only for tests and failure-state fixtures.
- Add an isolated loopback preview runner using the existing backend and a disposable local session, with the real catalog opened read-only by the tour services. Preserve the Maps shell and existing production auth/quote routes; do not deploy, merge or alter the served main checkout.
- Refine preview microcopy: use the requested conversational hero line and distinct numeric examples for minimum and maximum nights.
- Refine round-three offer presentation: compact evidenced images, clear treatment of visually identical detail choices, and «استعلام آنی» wording.
- Integrate the committed v2 follow-up and refine the preview: Tahagasht cards omit their repeated promotional image, and quote expiry is shown as a readable Jalali date and Tehran time.
- Finish integration with the `offer-search-4` contract: gate the new UI on the authenticated v2 feature flag, retain the unchanged v1 Tours UI when disabled, display explicit unknown dates and projection-rebuild recovery, and collapse repeated same-tour search rows without losing distinct choices.
- Correct the preview's Jalali date presentation and input validation: isolate compact-summary date text in RTL, reject impossible dates from URL state or conversion helpers, verify ISO/Jalali round trips at calendar boundaries, and remove the duplicate empty-date helper.
- Make destination and origin controls discoverable pickers: open counted popular choices on focus, retain source-backed destination autocomplete while typing, provide complete searchable lists, and expose keyboard, focus and selected-chip behavior before owner approval.
- Refine the review picker to use one scrollable suggestion list, one focus ring and matching in-field affordances, then consume the committed Persian `/places` parent labels from a refreshed private catalog preview.
- Verify the later committed v2 place-option cleanup in the same isolated preview: backend-hidden Latin-only and duplicate province choices must not reappear in the popular destination picker.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-tour-browser`: additive preview behavior for unified v2 offer search and detail presentation.

## Impact

Only worktree frontend assets, preview runner, fixture/test utilities and this OpenSpec change. The v2 backend contract is delivered by `unified-offer-search-v2`; no production backend or deployed service changes are included.

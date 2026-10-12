## Why

The deployed unified Tours detail still exposes browser-native Gregorian quote dates and Latin numeric inputs inside an otherwise Persian Jalali flow. The Tours tab also retains the Map tab's “Google Maps” source badge, which misidentifies the current section.

## What Changes

- Reuse the unified Jalali calendar sheet for one outbound/return range in a supported instant-quote form. Respect offer-owned `quote_inputs.constraints`; continue sending the same ISO `start_date` and `end_date` fields.
- Display quote-room numbers with Persian digits while accepting Persian, Arabic, and Latin digit entry. Preserve the quote request structure and validation.
- Hide the Maps source badge while the unified Tours tab is active and restore it on the Map tab. The v1 Tours controller remains unchanged.
- Verify the picker, request shape, tab badge, and 390 px light/dark preview captures without calling the live service.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-tour-browser`: Localized, constrained unified quote inputs and tab-specific source badge behavior.

## Impact

The isolated worktree's unified Tours core/controller/CSS, focused tests and preview check script change. The v2 backend, quote endpoint, catalog, agency crawlers, Maps search and production service do not change. The controller merges and deploys separately.

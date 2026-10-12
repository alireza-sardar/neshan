## Context

The unified Tours search already has a Jalali range sheet, but the offer quote form still uses native Gregorian date inputs. Its per-offer `quote_inputs.constraints` supplies the departure horizon, nights range, and room limits. The common app header retains the Map source label when v2 Tours is visible.

## Goals / Non-Goals

**Goals:** One bounded Jalali departure/return selection, Persian numeric display with flexible digit entry, unchanged quote request structure, and a tab-specific source badge.

**Non-Goals:** Changes to the quote backend, tour search date filters, legacy Tours controller, or live service.

## Decisions

- Use the existing calendar dialog in a quote mode with a quote-owned selection callback. Search mode keeps its current hash-backed state. Quote mode uses UTC today plus the offer-owned departure horizon and night bounds; invalid days and incomplete ranges cannot be applied. Hide quick ranges in quote mode because they may bypass a minimum stay.
- Keep ISO dates in the quote form's internal fields and format only the visible selection. The submit handler retains its existing payload assembly and the backend remains authoritative for validation.
- Use text inputs with numeric keyboards for traveler counts, normalize Persian/Arabic/Latin digits to Persian on display, and parse ASCII digits for validation and request assembly.
- Toggle the existing header source badge when the v2 tab controller changes tabs. Map keeps its current badge; the legacy Tours controller remains untouched.

## Risks / Trade-offs

- **UTC/local day differences:** Match the backend's documented `today_utc` constraint rather than local time; backend validation remains final.
- **Offer selection changes:** Build the picker and bounds from the selected offer's `quote_inputs`, without retaining a previous offer's date range.
- **Shared calendar state:** Quote and search modes use separate stored selections so opening a quote does not mutate search filters or URL state.

## Migration Plan

Frontend-only change on an isolated branch. Merge/deploy is outside this work order; rollback is reverting this commit.

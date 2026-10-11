## Why

Tour details label both calendar conversions and inferred return dates «محاسبه‌شده», making their reliability unclear. Kusadasi hotel variants repeat the identical six-night/seven-day duration in the trip summary.

## What Changes

- Explain converted Jalali departure dates separately from return-date estimates and published-window boundaries.
- Preserve original schedule text and avoid implying converted/estimated dates confirm flight or inventory availability.
- Render identical variant duration facts once; omit unnamed variants whose duration repeats the main trip duration while preserving named or genuinely different options.
- Verify against saved Kusadasi records, date conversion evidence and an isolated browser regression; publish the corrected static asset without restarting active jobs.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-tour-browser`: add clear source-date explanations and nonredundant duration summaries.

## Impact

Tour detail rendering in `telegram_web/assets/tours.js`, targeted UI regression checks, tour usage documentation and OpenSpec artifacts. Existing normalization, exact date filtering, availability, offer/hotel associations, private data and Maps jobs are preserved. No catalog migration or new live crawl is needed.

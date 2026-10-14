## Why

Two Dalahoo persisted-catalog regressions rely on departures captured on 2026-10-12 but query the catalog using the wall clock. Once some fixture departures passed on 2026-10-14, the expected current result counts became false even though the source relationships and expiry rules were unchanged.

## What Changes

- Inject a fixed 2026-10-12 UTC clock into the two legacy query assertions, matching the fixtures' observation day.
- Retain production expiry and current-offer rules; add an explicit later-clock assertion so an expired departure remains excluded.
- Run focused and full tests to distinguish fixture drift from a runtime defect.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `tour-query-pricing`: preservation delta for the unchanged internal historical inspection boundary, required by the installed OpenSpec workflow for a test-only maintenance change.

## Impact

Only `tests/test_dalahoo_provider.py` and `tests/test_dalahoo_narratives.py` change. No crawler, catalog, API, service, fixture capture, or deployed data changes. This test maintenance does not require a new source observation; existing source fixtures and their timestamps remain the evidence under test.

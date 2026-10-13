## Why

The Arand preview exposes a source-backed partial price with IRR and USD components, but the generic Tours card currently says only «از / نیاز به استعلام». The API already provides each amount and a separate mandatory visa charge, so the UI loses useful evidence.

## What Changes

- Render supported original-currency base components on cards and detail choices when `price.original` is absent, without combining currencies or implying a payable total.
- Label separately priced known mandatory extras, such as visas, and keep the partial/confirmation wording visible.
- Add generic formatter and browser regressions. No agency-specific UI condition, API contract change, price math change or live quote change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-tour-browser`: Expand concise truthful offer presentation for multi-currency partial bases and separately priced extras.

## Impact

`telegram_web/assets/unified-tours-core.js`, `unified-tours.js`, generic UI tests and preview screenshots. The work stays on the isolated Arand preview branch; the running Mini App is untouched.

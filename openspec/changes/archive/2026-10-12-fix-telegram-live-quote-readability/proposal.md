## Why

Tahagasht live quote cards currently expose raw source datetimes, browser-local expiry times and ambiguous mixed-direction flight/list text. This makes date-selected room and flight results difficult to read on phones.

## What Changes

- Render Persian Jalali dates and 24-hour times consistently, with an explicit source-wall-clock versus Tehran observation-time policy.
- Isolate mixed-direction flight routes, codes, numbers and select option labels.
- Replace ranked room lists with unranked structured rows, omitting empty facts and consolidating identical descriptions with their occurrence count.
- Add deterministic formatter/rendering checks and before/after attached-browser evidence.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-tour-browser`: extend authenticated date-selected live quote readability with explicit datetime policy, isolated routes and unranked room presentation.

## Impact

Frontend assets and local UI verification only; no API/schema/provider/pricing/selection changes, crawler scans or new dependencies. Preserve authentication/CSRF, freshness, exact source routes, bounded quote transport, room allocation cardinality, currency math and confirmation rules. No deployment, service restart or push. Worker_2's Hipersia files and capability index are outside scope.

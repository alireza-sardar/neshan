## Why

Remaining Tahagasht unbound detail rates include a second source layout: one package rate table and explicitly named hotels under «هتل‌های محل اقامت». Raw extraction retains their facts but loses the package-level relationship; repeated category advertisements also look like hotel rate choices.

## What Changes

- Audit every currently visible unbound detail package against raw extraction, normalized catalog and the known-profile CDP source; compare freshness and price fidelity.
- Preserve an explicitly identified fixed package accommodation group for the single-table layout, without guessing associations for ambiguous or alternative hotel sections.
- Distinguish category starting-price advertisements in the app and retain their source provenance and unspecified room basis.
- Version/replay affected archived detail extraction and normalization, preserving source history; verify actual persisted app data.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `tahagasht-archive`: capture package-level hotel/rate section scope alongside price-card scope.
- `tour-normalization`: bind one evidenced package table to its explicitly published fixed hotel group, preserving unresolved scope.
- `telegram-tour-browser`: distinguish category advertisements from detail hotel choices.

## Impact

Tahagasht Python/browser extraction, provider normalization versions, scoped raw/catalog replay, fixtures and app wording. Shared ABC, availability, exact locations, currency/date contracts and live quote collection remain unchanged. No new dependencies or deployment service restart. Existing operator Chrome and unrelated Hipersia work are preserved.

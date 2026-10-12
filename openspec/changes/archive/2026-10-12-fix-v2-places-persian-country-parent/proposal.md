## Why

The v2 place autocomplete labels استانبول with parent “Istanbul”. The lookup prefers an English foreign region over the registry’s evidenced Persian country, and the same pattern affects 17 foreign cities.

## What Changes

- Display the Persian country as the parent of foreign places when a reviewed country-code mapping exists.
- Return a null parent when that mapping is missing or has no Persian name. Preserve the existing domestic province hierarchy and place search/count behavior.
- Audit all foreign registry entries and cover the result through a regression test.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-tour-browser`: specify the foreign place parent label and unknown fallback in the additive v2 places contract.

## Impact

Only the `parent_name_fa` field of `GET /api/tours/v2/places` changes for affected foreign records. Canonical place identities, filtering, offer facts, v1, the catalog projection and quote behavior are preserved. No deployment or service restart is part of this change.

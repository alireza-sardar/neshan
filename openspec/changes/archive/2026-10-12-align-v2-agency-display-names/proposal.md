## Why
V2 meta uses Persian agency names, but search/detail inherited a bilingual fallback from some bundles. Result metadata must match the agency picker.

## What Changes
- Reuse one reviewed Persian display-name mapping for v2 meta, search and detail.
- Rebuild the projection with a bumped compatibility version and verify responses.

## Capabilities
### New Capabilities
None.
### Modified Capabilities
- `telegram-tour-browser`: consistent Persian agency metadata across v2 endpoints.

## Impact
V2 projection/service, focused regression and saved-catalog evidence. V1, source collection, quotes, frontend, pricing and eligibility are preserved. No deployment or service restart.

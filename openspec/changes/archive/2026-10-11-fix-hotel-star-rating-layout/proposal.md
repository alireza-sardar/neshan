## Why

Hotel star ratings mix Persian numbers, neutral star symbols and English/Persian hotel names in plain RTL text. The number and star can reorder or separate, making the hotel's rating unclear.

## What Changes

- Keep each known Persian star count and star symbol together in stable visual order on tour cards and hotel detail headings.
- Isolate hotel name direction so English and Persian names cannot displace ratings or separators.
- Verify mobile wrapping, mixed-language names, unknown ratings, accessibility and the running app's static assets.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-tour-browser`: add stable readable hotel star ratings in the Persian UI.

## Impact

Tour rendering and styles, focused isolated browser verification and OpenSpec evidence. Hotel values, offer associations, filters, dates, routes and Maps quota remain unchanged. No catalog migration, crawl or service restart is required.

## Why

After a reboot, the monotonic six-hour user timer can wait hours before its first refresh while 24-hour offer evidence expires, leaving Tours empty. Separately, explicit price/date/duration sorts can put offers with unknown destination facts ahead of tours matching the destination the user selected.

## What Changes

- Provide a repository-owned six-hour calendar timer with a prompt boot activation, persistent catch-up, small jitter and the existing single-instance refresh guard. Correct the unit descriptions and document controller installation and recovery checks. The controller applies the user units; this change does not modify running services.
- Make an explicitly selected destination require an evidenced destination match in both strict and relaxed v2 search. Other unknown secondary facts can still be included in relaxed mode with their unknown labels.
- For every v2 sort, order fully matched offers before offers admitted only because secondary facts are unknown; explicit sort meaning is preserved within each relevance tier. Version the ranking so existing cursors cannot silently cross this change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `deployment-operations`: reboot-safe scheduled current-tour refresh and accurate service description.
- `tour-query-pricing`: exact destination admission and relevance-tier precedence for explicit v2 sorts.

## Impact

The repository-owned systemd refresh units, Telegram deployment runbook, shared v2 query reader and ranking documentation/tests change. No crawler, live catalog, operator Chrome, systemd user unit, or running Telegram service is changed by this implementation. The older live `offer-search-6` catalog requires a compatible staged `offer-search-7` projection before the controller restarts the reader from this checkout.

# Unified Tours UI preview

This branch previews one offer-level Tahagasht and Dalahoo search at `http://127.0.0.1:8790/#tours`. It runs from the isolated `.worktrees/unified-tours-ui` checkout and does not change the live Mini App in the main checkout. Normal viewing uses the real v2 HTTP endpoints. `?preview=1` selects the bounded fixture and its empty, warning, stale, network-error and catalog-change demonstrations.

The private read-only preview snapshot was refreshed at **2026-10-12 16:26:30 UTC** from the shared catalog using SQLite's consistent read-only backup, then rebuilt only on the private copy to projection version `offer-search-4` after backend commit `d7d0df2`. The 436,883,456-byte snapshot indexed 1,381 products and 2,402 offers with both agencies ready; the shared catalog was not modified. The fixture samples **58 eligible offer-level results: 30 Tahagasht and 28 Dalahoo**. Its detail excerpts retain public offer-owned quote inputs. The fixture is bounded and sanitized, not a full crawl or proof of bookable inventory. Missing origin, route, date, hotel and price facts remain unknown.

From this worktree, regenerate the fixture using the private catalog snapshot and the local Tahagasht archive:

```sh
/home/sapo/Desktop/Finabce/other_projects/neshan/.venv/bin/python scripts/build_unified_tours_preview.py \
  --catalog var/health/unified-tours-ui/catalog-v4-preview.sqlite3 \
  --archive /home/sapo/Desktop/Finabce/other_projects/neshan/var/tahagasht/tahagasht.sqlite3 \
  --output telegram_web/assets/unified-tours-preview.json
```

Start the separate preview server from the worktree; it enables v2 only for this disposable loopback session and leaves production's disabled-by-default flag unchanged:

```sh
/home/sapo/Desktop/Finabce/other_projects/neshan/.venv/bin/python scripts/serve_unified_tours_preview.py \
  --catalog var/health/unified-tours-ui/catalog-v4-preview.sqlite3 \
  --archive /home/sapo/Desktop/Finabce/other_projects/neshan/var/tahagasht/tahagasht.sqlite3
```

The authenticated `/api/me.features.tours_v2_enabled` flag selects the UI. When false, the original v1 Tours markup and controller load; when true, the unified v2 UI loads. The preview runner enables v2 only for its disposable loopback session. `?preview=1` selects bounded fixtures only after the flag is enabled and cannot bypass the gate. A second local server on port 8791 with `--v2-disabled` supplies the flag-off screenshot.

The preview uses offer-owned `quote_inputs` from v2 detail and submits supported requests to the existing authenticated quote route. Tahagasht cards omit their repeated promotional graphic entirely. Other agency images, when present and non-generic, use lazy-loaded 16:9 thumbnails no taller than 140 px. Quote expiry is displayed as a Jalali date and 24-hour Tehran time; invalid or offset-free timestamps are not printed raw. Visually identical detail offers are reduced to one choice with an inquiry note, while distinct choices remain selectable. `date.kind=unknown` reads «تاریخ نامشخص»; a 503 `projection_rebuild_needed` shows a retryable update state.

The CDP review script `scripts/check_unified_tours_ui.py` captures real-data states at 320, 390 and 1280 px in light and dark themes under `var/health/unified-tours-ui/`. It also captures `unknown-date-390-light.png`, `projection-rebuild-fixture-390-light.png`, and `flag-off-v1-390-light.png`. Its `quote-expiry-fixture-390-light.png` uses a synthetic quote response to test timestamp presentation and request shape without making a live quote request. It owns and closes only its preview tab. The UI OpenSpec change stays active until owner review.

The unknown-date screenshot's restored `2099-01-01` filter is valid and converts to **۱۲ دی ۱۴۷۷**. The earlier compact bar visually merged its inline separator with the day at small RTL size; isolated date text and bordered segment spacing now make the value distinct. Date conversion also rejects impossible Gregorian/Jalali dates instead of allowing JavaScript to roll them into another month, and the empty date field no longer repeats the on-request checkbox text.

Destination and origin are now discoverable pickers. Focusing an empty destination shows eight current popular choices in each of «خارجی» and «داخلی», with source-backed counts; one bounded suggestion list scrolls through both sticky-headed groups without nested scrollbars. Typing continues to use the debounced `/places` endpoint, while «همه مقصدها…» opens a complete searchable sheet. After `d7d0df2`, the real Istanbul suggestion shows Persian parent «ترکیه». Both fields use one 2 px focus indicator and a labelled icon button integrated into the field. The same row and keyboard interaction is used for popular origins. Selected locations become removable field chips, and exact place IDs remain in the shareable hash. A generated public country-code index from `travel_crawlers/core/search_places.json` supports truthful regional grouping; the two observed destinations without reviewed country ownership stay in «سایر مقصدها» in the full sheet. `scripts/check_unified_tours_pickers.py` captures `destination-open-390-light.png`, `destination-open-390-dark.png` and `destination-typing-390-light.png` through one owned operator-Chrome tab. It checks both groups, typed results, keyboard selection, exact IDs, no-result feedback, the full sheet, outside-tap closure, origin selection, 44 px rows and explicit light/dark modes.

Picker verification on the refreshed private preview: the focused Python UI/backend contract tests passed (11/11), the Node formatter/adapter check passed, and the isolated Python baseline passed (407 tests, one skip). The full CDP regression passed at 320/390/1280 px in both themes with no horizontal overflow, a 44 px minimum visible button height and measured text/surface contrast of 14.7:1 light and 13.95:1 dark. The final picker-only CDP pass also checked complete rows at 600 px viewport height; it took 4.681 s wall time, 0.130 s Python CPU and 34,904 kB VmHWM, preserving both pre-existing operator tabs. The full CDP regression took 11.398 s wall time, 0.341 s Python CPU and 41,488 kB VmHWM. Preview server RSS after checks was 84,596 kB. Strict validation passed for the active change and all 27 canonical specs. These observations cover the worktree preview and its bounded catalog snapshot, not deployed traffic.

## Controller rollout after owner approval

From the clean main checkout, merge with `git merge --no-ff unified-tours-ui`. This brings in the worktree's frontend assets, preview scripts/tests/docs, and the active OpenSpec change; it does not set the production flag. Rebuild the production catalog with `.venv/bin/python scripts/rebuild_tour_search.py --catalog var/travel-catalog/catalog.sqlite3` and confirm both agency projections report ready at `offer-search-4`. The deployed service reads `TELEGRAM_TOURS_V2_ENABLED` from `/home/sapo/.config/neshan-telegram/bot.env` via its user systemd unit. Set that variable to `1` only after the rebuild and approval, then run `.venv/bin/python scripts/deploy_telegram_tours.py` from main; this waits for current Maps jobs before restarting the service.

For smoke checks, confirm `/api/meta` responds, an authenticated `/api/me` reports `features.tours_v2_enabled: true`, the authenticated v2 meta/places/search/detail routes work without a projection 503, both agencies appear in one Tours result list, and a supported Tahagasht offer exposes its quote form. Verify flag-off behavior with `TELEGRAM_TOURS_V2_ENABLED=0`: after the guarded restart, `/api/me` reports false and the original v1 Tours UI loads. Rollback is to set that flag to `0` in the same environment file and rerun `.venv/bin/python scripts/deploy_telegram_tours.py`; v1 stays available while the v2 catalog projection can remain in place. These steps are for the controller and were not executed for this preview.

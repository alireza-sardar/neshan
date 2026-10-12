# Unified Tours UI preview

This branch previews one offer-level Tahagasht and Dalahoo search at `http://127.0.0.1:8790/#tours`. It runs from the isolated `.worktrees/unified-tours-ui` checkout and does not change the live Mini App in the main checkout. Normal viewing uses the real v2 HTTP endpoints. `?preview=1` selects the bounded fixture and its empty, warning, stale, network-error and catalog-change demonstrations.

The private read-only preview snapshot was copied from the local catalog after backend commit `8d414be`, with projection version `offer-search-3`. The fixture samples **58 eligible offer-level results: 30 Tahagasht and 28 Dalahoo**. Its detail excerpts retain public offer-owned quote inputs; 25 sampled Tahagasht detail offers support a quote form. The fixture is bounded and sanitized, not a full crawl or proof of bookable inventory. Missing origin, route, date, hotel and price facts remain unknown.

From this worktree, regenerate the fixture using the private catalog snapshot and the local Tahagasht archive:

```sh
/home/sapo/Desktop/Finabce/other_projects/neshan/.venv/bin/python scripts/build_unified_tours_preview.py \
  --catalog var/health/unified-tours-ui/catalog-v3-preview.sqlite3 \
  --archive /home/sapo/Desktop/Finabce/other_projects/neshan/var/tahagasht/tahagasht.sqlite3 \
  --output telegram_web/assets/unified-tours-preview.json
```

Start the separate preview server from the worktree; it enables v2 only for this disposable loopback session and leaves production's disabled-by-default flag unchanged:

```sh
/home/sapo/Desktop/Finabce/other_projects/neshan/.venv/bin/python scripts/serve_unified_tours_preview.py \
  --catalog var/health/unified-tours-ui/catalog-v3-preview.sqlite3 \
  --archive /home/sapo/Desktop/Finabce/other_projects/neshan/var/tahagasht/tahagasht.sqlite3
```

The preview uses offer-owned `quote_inputs` from v2 detail and submits supported requests to the existing authenticated quote route. Tahagasht cards omit their repeated promotional graphic entirely. Other agency images, when present and non-generic, use lazy-loaded 16:9 thumbnails no taller than 140 px. Quote expiry is displayed as a Jalali date and 24-hour Tehran time; invalid or offset-free timestamps are not printed raw. Visually identical detail offers are reduced to one choice with an inquiry note, while distinct choices remain selectable.

The CDP review script `scripts/check_unified_tours_ui.py` captures real-data states at 320, 390 and 1280 px in light and dark themes under `var/health/unified-tours-ui/`. Its `quote-expiry-fixture-390-light.png` uses a synthetic quote response to test timestamp presentation and request shape without making a live quote request. It owns and closes only its preview tab. The UI OpenSpec change stays active until owner review and any remaining rollout work are complete.

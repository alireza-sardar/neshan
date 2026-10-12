## Verification

- `node --check telegram_web/assets/unified-tours.js`: passed.
- `node tests/unified_tours_ui.test.cjs`: passed quote bounds, invalid ranges, Persian/Arabic/Latin digit display, existing formatter/state/adapter checks.
- `/home/sapo/Desktop/Finabce/other_projects/neshan/.venv/bin/python -m unittest tests.test_unified_tours_ui -v`: 5 passed.
- `/home/sapo/Desktop/Finabce/other_projects/neshan/.venv/bin/python -m unittest discover -s tests -v`: 424 tests, OK (1 skipped), 52.857 seconds.
- `/home/sapo/Desktop/Finabce/other_projects/neshan/.venv/bin/python scripts/check_unified_tours_quote_polish.py`: passed against the isolated worktree preview at `127.0.0.1:8790` through one owned tab on the existing Chrome CDP session. Captured 390 px light/dark form and calendar states under `var/health/unified-tours-polish/`; both themes asserted. Verified no native date inputs, offer-bounded picker states, Jalali display and ISO hidden values, unchanged URL hash, Persian adult digits from Latin/Arabic input, Map badge restored after tab switch, and two intercepted quote payloads retaining ISO dates and party structure. No live quote endpoint was called; operator tabs were preserved. Browser check elapsed 4.45 seconds.
- `openspec validate polish-unified-tours-quote-and-header --strict`: passed before archive.

## Scope

The screenshots and quote interception use the isolated preview server; no production service was restarted or changed. The local catalog snapshot remains uncommitted and ignored. The backend remains authoritative for final quote validation.

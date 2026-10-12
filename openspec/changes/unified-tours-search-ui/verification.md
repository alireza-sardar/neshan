# Verification, 2026-10-12

- Generated `telegram_web/assets/unified-tours-preview.json` from the read-only local catalog with `current_bundle`: 59 bounded offer results, 30 Dalahoo and 29 Tahagasht. Unknown source facts remain null. This is a preview sample, not a full crawl or inventory guarantee.
- `.venv/bin/python -m unittest tests.test_unified_tours_ui -v`: 3 tests passed.
- `.venv/bin/python -m unittest discover -s tests -v`: 363 tests passed, 1 skipped, 49.139 seconds (captured in `/tmp/neshan-unified-ui-baseline.log`).
- `node --check` on all three new JS modules and `git diff --check`: passed.
- `openspec validate unified-tours-search-ui --strict`: valid. `openspec validate --specs --strict`: 27 passed, 0 failed.
- Attached to existing operator Chrome over `127.0.0.1:9339`, opened only one temporary preview tab, inspected widths 320/390/1280 in light/dark and required state screenshots, then closed only that tab. Screenshots are in `var/health/unified-tours-ui/`. No operator tabs or services were restarted or closed.
- Browser-computed document scroll width was below each viewport width. Representative buttons were at least 44 px high, card body 14 px, inputs 16 px. Text/surface contrast: 14.70:1 light and 13.95:1 dark; muted/surface 6.31:1 and 8.90:1. This was a measured preview inspection, not a full automated accessibility audit.
- Browser check: six loopback navigations; 8.578 seconds elapsed, 0.219 seconds Python CPU, peak Python VmHWM 43,876 KiB. Chrome and driver resource use excluded.

The change stays active for owner preview approval and final backend contract alignment. Contract gaps and limitations are documented in `docs/UNIFIED_TOURS_UI_PREVIEW.md` and `design.md`.

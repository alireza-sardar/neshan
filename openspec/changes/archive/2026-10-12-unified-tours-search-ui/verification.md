# Verification, 2026-10-12

## Owner approval and archive readiness

- The owner approved the unified Tours UI preview for the controller's later merge and deployment. All 45 tasks in this change are checked complete. This approval authorizes archiving and synchronizing the `telegram-tour-browser` delta; it does not itself enable the production feature flag.
- Final isolated baseline: `/home/sapo/Desktop/Finabce/other_projects/neshan/.venv/bin/python -m unittest discover -s tests -v` ran 412 tests in 48.608 seconds: OK, one skipped. It was run once for this approval pass.
- `openspec validate unified-tours-search-ui --type change --strict --no-interactive` passed before archival. `openspec archive unified-tours-search-ui --yes` completed and synchronized eight added requirements into `telegram-tour-browser` (25 requirements, 100 scenarios total). `openspec validate --specs --strict --no-interactive` passed all 27 canonical specs, with zero failures.
- The ignored preview SQLite snapshot and screenshots are excluded from the commit. Main checkout, production catalog, deployed service, and production feature flag are untouched.

## Controller date-boundary review

- The restored URL hash for `unknown-date-390-light.png` contains `date_from=2099-01-01`. Before this fix, Chrome's actual compact-bar text and the formatter both returned `۱۲ دی ۱۴۷۷`; there was no date-conversion overflow or hash corruption. The single inline RTL text run visually joined the middle-dot separator to the small Persian day number. The compact bar now renders separately isolated, bordered segments. The default empty-date note is hidden; its checkbox retains the on-request wording.
- Added strict ISO validation before state serialization/display and a Jalali-to-ISO inverse with round-trip checks. Unit cases cover 2025 leap Esfand ۳۰, 2026 and 2027 March ۲۰/۲۱, both ends of every Gregorian month in 2024–2028, every Jalali month boundary in 1402–1406, the sample date in 2099, the representable upper ISO date, and impossible Gregorian/Jalali dates. Invalid restored hash dates become null rather than rolling into another day.
- `.venv/bin/python -m unittest tests.test_unified_tours_ui tests.test_unified_tours_preview_server -v`: 5 passed. `.venv/bin/python -m unittest discover -s tests -v`: 405 ran in 46.024 seconds; 1 skipped, otherwise passed. JavaScript syntax and `git diff --check` passed.
- `openspec validate unified-tours-search-ui --strict`: valid; `openspec validate --specs --strict`: 27 passed, 0 failed.
- Re-shot `unknown-date-390-light.png` and `default-390-dark.png` with the full owned-tab CDP script. It asserted the isolated date segment reads exactly `۱۲ دی ۱۴۷۷` and the default note is hidden. The last capture covered 11 loopback navigations in 9.248 seconds, 0.315 seconds Python CPU, 41,444 KiB peak Python VmHWM; both pre-existing operator tabs stayed open. Chrome/driver use is excluded. The v2 preview remains on port 8790; there was no merge, deployment, production catalog write, or deployed-service restart.

## Final gated v2 preview against `4d097ea`

- Rebasing onto main `4d097ea` completed without conflict. A read-only SQLite backup of the shared catalog produced a 436,883,456-byte ignored private snapshot in 1.05 seconds. The streamed rebuild ran only on that copy: `products_rebuilt=1381`, `offers_indexed=2402`, both agencies ready at `offer-search-4`. The shared catalog remained at `offer-search-3`.
- Regenerated the sanitized preview fixture from real v2 responses: 58 bounded current offer results (30 Tahagasht, 28 Dalahoo), including real place parent names, consolidated detail `offer_ids`, explicit unknown dates and offer-owned `quote_inputs`. This is not an exhaustive crawl or evidence of bookable capacity.
- `.venv/bin/python -m unittest tests.test_unified_tours_ui tests.test_unified_tours_preview_server tests.test_tours_v2_contract_gaps -v`: 11 passed. `.venv/bin/python -m unittest discover -s tests -v`: 405 ran in 46.662 seconds, 1 skipped, otherwise passed. `node --check` on changed JavaScript and `git diff --check` passed.
- `openspec validate unified-tours-search-ui --strict`: valid. `openspec validate --specs --strict`: 27 passed, 0 failed.
- The CDP capture used one owned preview tab against the two loopback worktree servers and preserved both pre-existing operator tabs. It checked real v2 default, unknown date, offers, filters, details, mixed agencies and empty result plus bounded fixture failure states, then flag-off v1. Six default captures cover 320/390/1280 px in explicit light/dark modes; each theme was asserted. Eleven navigations took 9.25 seconds, 0.335 seconds Python CPU and 41,520 KiB peak Python VmHWM, excluding Chrome/driver use.
- Browser-computed document width stayed below each tested viewport; minimum visible button height was 44 px, card/input fonts were 14/16 px. Text/surface contrast measured 14.70:1 light and 13.95:1 dark; muted/surface was 6.31:1 and 8.90:1. The flag-off capture asserted the original v1 form and controller, with no unified form/controller and `/api/me.features.tours_v2_enabled=false`. This is a scoped browser check, not a complete accessibility audit.
- `quote-expiry-fixture-390-light.png` intercepts a synthetic quote response to test the rendered time and request fields; no live source quote or production service was touched. The enabled preview stays on port 8790. The owner must approve before merge, production catalog rebuild, flag change, deploy and archival.

- Generated `telegram_web/assets/unified-tours-preview.json` from the read-only local catalog with `current_bundle`: 59 bounded offer results, 30 Dalahoo and 29 Tahagasht. Unknown source facts remain null. This is a preview sample, not a full crawl or inventory guarantee.
- `.venv/bin/python -m unittest tests.test_unified_tours_ui -v`: 3 tests passed.
- `.venv/bin/python -m unittest discover -s tests -v`: 363 tests passed, 1 skipped, 49.139 seconds (captured in `/tmp/neshan-unified-ui-baseline.log`).
- `node --check` on all three new JS modules and `git diff --check`: passed.
- `openspec validate unified-tours-search-ui --strict`: valid. `openspec validate --specs --strict`: 27 passed, 0 failed.
- Attached to existing operator Chrome over `127.0.0.1:9339`, opened only one temporary preview tab, inspected widths 320/390/1280 in light/dark and required state screenshots, then closed only that tab. Screenshots are in `var/health/unified-tours-ui/`. No operator tabs or services were restarted or closed.
- Browser-computed document scroll width was below each viewport width. Representative buttons were at least 44 px high, card body 14 px, inputs 16 px. Text/surface contrast: 14.70:1 light and 13.95:1 dark; muted/surface 6.31:1 and 8.90:1. This was a measured preview inspection, not a full automated accessibility audit.
- Browser check: six loopback navigations; 8.578 seconds elapsed, 0.219 seconds Python CPU, peak Python VmHWM 43,876 KiB. Chrome and driver resource use excluded.

The change stays active for owner preview approval; current scope and limitations are documented in `docs/UNIFIED_TOURS_UI_PREVIEW.md` and `design.md`.

## Backend follow-up and owner refinements, 2026-10-12

- Rebasing `unified-tours-ui` onto main commit `8d414be` completed without conflicts. A read-only SQLite backup of the main catalog produced the ignored 436,883,456-byte `offer-search-3` private snapshot in 1.72 seconds. The separate preview server reads that copy on port 8790; no main catalog write or deployed-service restart occurred.
- Regenerated a bounded sanitized fixture from real v2 services and the local non-persisting quote descriptor: 58 eligible offer results (30 Tahagasht, 28 Dalahoo), 78 retained detail offers, 25 supported quote inputs. The sample is not exhaustive or a booking-capacity guarantee.
- `.venv/bin/python -m unittest tests.test_unified_tours_ui tests.test_unified_tours_preview_server -v`: 4 tests passed. `.venv/bin/python -m unittest discover -s tests -v`: 398 tests passed, 1 skipped, 48.346 seconds. The backend follow-up's v2 tests were included in that baseline.
- CDP check in one owned tab against the real worktree backend: 320/390/1280 px, both themes and named states; no horizontal overflow, visible buttons at least 44 px, card/input font sizes 14/16 px. Computed text/surface contrast was 14.70:1 light and 13.95:1 dark; muted/surface was 6.31:1 and 8.90:1. All two pre-existing tabs remained open. Seven loopback navigations took 8.341 seconds, 0.283 seconds Python CPU, and 40,788 KiB peak Python VmHWM; Chrome/driver resource use is excluded.
- The script confirmed no loaded Tahagasht card has an image and that quote requests carry an offer-owned source origin but omit `offer_id`. `quote-expiry-fixture-390-light.png` uses a synthetic response to verify the Jalali/Tehran validity label. No live source quote was made in this check. All other screenshots were refreshed from real v2 responses.
- The v2 follow-up resolves the previously recorded `/places` failure and missing zero/availability facet counts. The separate preview runner sets its existing v2-enable option; production keeps the default disabled. Source-unknown dates/origins and native quote date inputs remain as described in `design.md`.

## Controller review round 1

- `.venv/bin/python -m unittest tests.test_unified_tours_ui -v`: 3 tests passed, including updated JS assertions for Jalali month conversion, route display, zero-night labels, and repeat-departure grouping boundaries.
- `.venv/bin/python -m unittest discover -s tests -v`: 363 tests passed, 1 skipped, 54.342 seconds; output saved at `/tmp/neshan-unified-ui-review1-baseline.log`.
- The CDP check regenerated the original screenshot names and added `calendar-390-light.png` and `detail-grouped-dates-390-light.png`. It asserted each captured light/dark mode, 390×850 hero CTA position, compact-bar height, route grouping/detail date choice, Jalali-to-ISO form values, no horizontal overflow and minimum representative button height. The scrolled 390 px captures use a 600 px high painted viewport, avoiding the prior blank lower screenshot area after headful Chrome resizing. Screenshot directory: `var/health/unified-tours-ui/`.
- Final CDP run: six loopback navigations; 9.834 seconds elapsed, 0.300 seconds Python CPU, 42,952 KiB Python VmHWM; Chrome/driver excluded. Three pre-existing tabs remained open. Text/surface contrast was 14.70:1 light and 13.95:1 dark; muted/surface 6.31:1 and 8.90:1. Computed card body and input fonts were 14/16 px, visible buttons at least 44 px.
- This is a bounded preview and visual inspection, not a production crawl, a complete accessibility audit, or live inventory verification. The backend contract gaps listed above remain pending.

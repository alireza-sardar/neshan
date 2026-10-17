# Verification and controller handoff — 2026-10-17 UTC

The controller deployed this change on 2026-10-17, and the first scheduled Narvan refresh completed successfully. The private preview evidence below preceded deployment; it is separate from the production evidence recorded at the end of this file.

## Source and fact scope

- Attached Playwright to the existing operator Chrome at `127.0.0.1:9339` in an owned context. On the 2026-10-17 09:52–09:54 UTC sole-owner repeat, each new window was parked tiny at the lower-left immediately using `cdp_small_window.small_page`. The Khalkhal, Kalardasht and Japan detail URLs each returned HTTP 200 and rendered a tour title and one per-tour «شروع سفر» CTA. Kalardasht's CTA used its product cart action; the other two were registration-channel pages. The rendered DOM parser returned `اردبیل - گیلان` for Khalkhal, `مازندران` for Kalardasht and no map-province claim for Japan; its title explicitly named Japan. No operator tab was closed, no contact URL was retained, and no source crawl was run for this change.
- The four sanitized normalized examples in `tests/fixtures/narvan/search-bundles.json` represent Khalkhal, Kalardasht, Japan and Alimestan. They are fixed historical test evidence, not refreshed availability. Exact destination/place and rate-basis assertions run against these and source-shaped DOM fixtures. The per-page international title is the evidence for its country; connecting-flight fields do not create visited regions.
- The source geographic icon conveys a destination region. For domestic pages, only exact reviewed province phrases are mapped; ambiguous names remain unknown. Source-owned origin cities take precedence over a reviewed same-agency meeting-point fallback; the fallback citation is omitted when the source already provides a city.

## Private catalog and congruence

Command: `NARVAN_TOURS_ENABLED=1 ARAND_TOURS_ENABLED=1 .venv/bin/python scripts/stage_narvan_tours.py --base var/travel-catalog/catalog.sqlite3 --narvan var/narvan-dev/qualification-20261017/catalog.sqlite3 --output var/health/narvan-front/repro.sqlite3 --report var/health/narvan-front/stage-report.json` (absolute paths were used from the worktree). SQLite backup and import made **0 network requests**. It examined 29 qualified-catalog products, imported 26 current bundles, rebuilt `offer-search-8` for 1,606 products, passed `PRAGMA integrity_check`, and verified the other agencies' indexed fact fingerprint was unchanged. Other current counts before/after: Tahagasht **847**, Dalahoo **122**, Arand **41**. Narvan: **26**. This is a time-limited snapshot of 2026-10-17 qualification.

Narvan coverage from `scripts/benchmark_tour_search.py` on the other staged copy: origin city **24/26**, meeting point **12/26**, resolved stops **17/188**, comparable IRR base **1/26**, duration **26/26**, availability checked **26/26**, 23 group tours and 3 day trips. Unknown rates and geography remain unknown. `/places` returned one Persian entry each for خلخال (2 Narvan results), کلاردشت (1) and ژاپن (8 results across agencies). One-agency strict destination searches returned خلخال **2**, ژاپن **1**.

| Narvan-only filter example | Capability | Relaxed total | Fully matched | Unknown | Contradicted | Strict total |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Origin تهران | partial | 26 | 24 | 2 | 0 | 24 |
| Destination ژاپن | partial | 1 | 1 | 0 | 25 | 1 |
| Date 2026-10-18…2026-11-15 | exact | 13 | 13 | 0 | 13 | 13 |
| Duration 1–3 nights | partial | 9 | 9 | 0 | 17 | 9 |
| Price ≤ 60,000,000 IRR | partial | 26 | 1 | 25 | 0 | 1 |
| Stars ≥ 5 | partial | 26 | 0 | 26 | 0 | 0 |
| Meal plan BB | unsupported | 26 | 0 | 26 | 0 | 0 |
| Bus transport | partial | 11 | 11 | 0 | 15 | 11 |
| On-request capacity | partial | 26 | 26 | 0 | 0 | 26 |
| Day trip | evidenced | 3 | 3 | 0 | 23 | 3 |

The matrix uses offer-level filters and the staged reader's `match.matched`/`match.unknown`; “contradicted” is 26 minus relaxed total for each independent request. Strict/relaxed regression and v1 compatibility also ran in the baseline suite.

## Sole-owner file audit

The mixed worktree was reviewed at commit `ba230c2`; “amend” identifies the corrective follow-up. No `.venv` symlink is staged or committed.

| File | Decision | Reason |
| --- | --- | --- |
| `.codex/skills/agc-front/SKILL.md` | Keep | Source-owned geography, short-lived freshness and generic UI handoff are covered. |
| `docs/NARVAN_CRAWLER.md` | Keep | Correct offline/selected-URL behavior and `offer-search-8` rollout dependency. |
| `docs/TELEGRAM_MINIAPP.md` | Amend | Correct the traffic example to the 26-product publication seed while retaining the 60-URL cap. |
| `docs/UNIFIED_TOURS_SEARCH.md` | Keep | Narvan is accurately default-off behind its enable flag. |
| `openspec/changes/publish-narvan-unified-tours/.openspec.yaml` | Keep | Installed schema metadata. |
| `openspec/changes/publish-narvan-unified-tours/README.md` | Keep | Accurate change scope. |
| `openspec/changes/publish-narvan-unified-tours/proposal.md` | Amend | Owner-approved preview and active-until-deploy scope, with the generic match-label correction added. |
| `openspec/changes/publish-narvan-unified-tours/design.md` | Amend | Add mandatory parked CDP window, exact seed traffic and generic match-label correction. |
| `openspec/changes/publish-narvan-unified-tours/specs/narvan-tour-crawler/spec.md` | Keep | Source-owned adapter, gate and bounded refresh scenarios match implementation. |
| `openspec/changes/publish-narvan-unified-tours/specs/telegram-tour-browser/spec.md` | Amend | Add Persian match-label requirement and retained scenario. |
| `openspec/changes/publish-narvan-unified-tours/tasks.md` | Amend | Track sole-owner CDP repeat and the generic label regression; deployment remains open. |
| `openspec/changes/publish-narvan-unified-tours/verification.md` | Amend | Record the per-file audit and parked-window measurements. |
| `scripts/check_narvan_front_ui.py` | Rewrite window creation; otherwise keep | `small_page` now parks the owned window immediately; checks the Persian query-match label. |
| `scripts/refresh_telegram_tours.py` | Keep | Registry-gated, selected-URL HTTP refresh is bounded and failure-isolated. |
| `scripts/stage_narvan_tours.py` | Keep | Offline SQLite backup/import verifies integrity and unchanged other-agency facts. |
| `systemd/neshan-tour-refresh.service` | Keep | Narvan and existing Arand enablement remain explicit. |
| `systemd/neshan-tour-refresh.timer` | Keep | Existing reboot-safe cadence remains; description covers Narvan. |
| `telegram_web/assets/unified-tours-core.js` | Keep | Generic capacity badge, positive agency count and summary-only adjacent route deduplication. |
| `telegram_web/assets/unified-tours-place-countries.json` | Keep | Both reviewed city IDs map to IR; aligned with the gazetteer. |
| `telegram_web/assets/unified-tours.js` | Amend | Generic UI corrections retained; raw `✓ query` chip changed to Persian `✓ نام تور`. |
| `tests/fixtures/narvan/README.md` | Keep | Fixture scope and fixed-date limitation are explicit. |
| `tests/fixtures/narvan/search-bundles.json` | Keep | Four public normalized examples; scan found no contact URL, email, opaque URL query or private auth/header string. |
| `tests/test_narvan_front.py` | Keep | Source-shaped and persisted facts, strict filtering, places and disabled gate covered. |
| `tests/test_tour_refresh_deployment.py` | Keep | Bounded registry-gated failure isolation and cohort limits covered. |
| `tests/test_tour_refresh_timer.py` | Keep | Reboot-safe schedule and both enabled agency flags covered. |
| `tests/unified_tours_ui.test.cjs` | Keep | Generic route, capacity and agency-count regressions covered. |
| `travel_crawlers/agencies/narvan/adapter.py` | Keep | Lazy default-off registration exposes only the agency-owned search adapter. |
| `travel_crawlers/agencies/narvan/search_facts.py` | Keep | Exact reviewed locations, explicit title countries and per-person basis preserve unknowns. |
| `travel_crawlers/core/search_places.json` | Keep | Two sourced city records are scoped to Narvan tour IDs; unstated province remains null. |
| `travel_crawlers/search_projection.py` | Keep `offer-search-8` | New place IDs change persisted stop/facet facts; the reader and writer share this version and an old projection returns rebuild-needed. |

## Browser and resource verification

Private preview: `http://127.0.0.1:8796/#tours`, served from this worktree with staged `var/health/narvan-front/catalog.sqlite3`. `scripts/check_narvan_front_ui.py --url http://127.0.0.1:8796 --out var/health/narvan-front` used an owned, immediately parked CDP window with an independent 390 px emulated viewport in light and dark. The final repeat produced **23 screenshots**, **25 successful v2 API responses**, **0 API errors**, operator tabs preserved. It checked Narvan agency chip, domestic/cart/international cards and details, خلخال place picker/filter, sort and advanced controls, four-agency mixed results, single-capacity label, compact versus full stop list, and the Persian `✓ نام تور` match badge. A separate staged-reader request confirmed all 26 Narvan fixed dates sort ascending under `sort=departure`. Examples: `domestic-card-390-light.png`, `cart-detail-390-dark.png`, `international-card-390-light.png`, `mixed-agencies-390-dark.png`. No authenticated production UI check was performed.

- Private staging command: 14.282 s elapsed, 12.899 s Python CPU, 121,892 KiB process peak RSS, one DB worker, zero network requests.
- Staged HTTP benchmark: 120 samples, search p95 **74.871 ms** (<500 ms target), meta p95 **5.004 ms** (<200 ms), 6.381 s elapsed, 6.373 s CPU, 124,884 KiB process peak RSS. In-process aiohttp/TestClient, isolated fixture auth, zero upstream requests; these are local process measurements, not production latency.
- Final parked CDP UI script: 8.16 s elapsed, 0.17 s Python CPU, 42,356 KiB Python process peak RSS; Chrome memory/CPU is excluded.

## Tests and limits

- `.venv/bin/python -m unittest tests.test_narvan_front tests.test_tour_refresh_deployment tests.test_tour_refresh_timer -v`: **15 passed** after the final fixture and unit-contract edits.
- `node tests/unified_tours_ui.test.cjs`: passed.
- `.venv/bin/python -m unittest discover -s tests -v`: **521 tests, 1 skipped, 0 failures** in 39.802 s after the sole-owner audit corrections. The one existing skip requires `TAHAGASHT_TEST_CDP`; it is not counted as a live check.
- `openspec validate publish-narvan-unified-tours --type change --strict --no-interactive`: valid. Relative links in `agc-front/SKILL.md`: 36 checked, 0 missing.
- `openspec validate --specs --strict --no-interactive`: 29 canonical specs passed. `git diff --check`: passed. `rg` found no agency slug or Persian agency name in `telegram_web/assets/unified-tours*.js/css`. Main remained at `928d065`, identical to this branch's merge base; no rebase was needed.
- Narvan's recurring selected-cohort refresh was unit-tested with subprocess mocks only. **No production Narvan refresh, shared-catalog write, service restart or deploy** occurred.
- The published catalog count can fall when the 24-hour listing evidence expires. A bounded recapture before rollout is required if the qualification snapshot has aged out. New tours are discovered by a separate reviewed inventory run; the six-hour timer renews the known cohort only.

## Controller deploy sequence (not executed here)

1. Review and merge `narvan-front`. Preserve the existing Arand enablement. Back up the shared catalog and Narvan archive, and ensure no tour refresh is running.
2. Check whether the 29 qualification records are still fresh. If not, selectively recapture those URLs to the Narvan archive with `narvan.cli crawl --listed-only --force-refresh --max-tours 60 --max-requests 80 --seconds 300 --delay 0.8` and repeated reviewed `--url` arguments. Do not run a full source inventory for rollout. Import only freshly qualified Narvan bundles into the shared catalog, retaining all other agencies' rows. For the still-fresh qualification catalog, the controller can run the following **offline**, after the backup (use the new qualification catalog path if recaptured):

   ```bash
   NARVAN_TOURS_ENABLED=1 ARAND_TOURS_ENABLED=1 .venv/bin/python - <<'PY'
   from pathlib import Path
   from travel_crawlers.catalog import TourCatalog
   from travel_crawlers.miniapp import current_bundle
   source = Path('var/narvan-dev/qualification-20261017/catalog.sqlite3')
   target = Path('var/travel-catalog/catalog.sqlite3')
   with TourCatalog(source, readonly=True) as src:
       bundles = [src.get_tour(row[0]) for row in src.db.execute("SELECT id FROM products WHERE agency_id='narvan' ORDER BY id")]
   current = [bundle for bundle in bundles if current_bundle(bundle)]
   if not 0 < len(current) <= 60:
       raise SystemExit('Narvan qualification absent, expired or above approved bound')
   with TourCatalog(target) as dst:
       for bundle in current:
           dst.save_bundle(bundle)
   print({'imported_current_narvan': len(current), 'network_requests': 0})
   PY
   ```

   Keep the separately backed-up qualification source archive at the default Narvan archive path for subsequent selected-URL refresh; do not overwrite an existing production archive without comparing it first.
3. Add `NARVAN_TOURS_ENABLED=1` to the protected Telegram service environment and to the installed refresh service. The repository refresh unit also explicitly retains `ARAND_TOURS_ENABLED=1`. Install the reviewed repository timer/service and run `systemctl --user daemon-reload`; inspect the next timer activation. Do not publish contact identifiers in the unit or logs.
4. With both agency flags set, run `.venv/bin/python scripts/rebuild_tour_search.py --catalog var/travel-catalog/catalog.sqlite3`. Confirm `offer-search-8`, ready agency states, Narvan current count, other-agency counts, and `/places` responses. The old reader returns `projection_rebuild_needed` until restarted, so pair rebuild and guarded restart closely.
5. Run `.venv/bin/python scripts/deploy_telegram_tours.py` only after the controller's active-job guard permits it. Smoke authenticated `/api/tours/v2/meta`, places, Narvan search/detail/cards and Tahagasht/Dalahoo/Arand counts; check refresh status. Keep the backup for rollback of code, flag, timer and projection together.
6. Record actual production smoke and refresh evidence, check task 3.4, then strictly validate and archive this change through normal OpenSpec synchronization. Both production checks are recorded below.

## Production deployment evidence, 2026-10-17

The controller reports deployment of merge `ab971e7` at about 10:00 UTC and the later `bd7e90d` sort clarification. The controller backed up the shared catalog under `var/deploy/narvan-20261017/` and kept a protected environment backup; this audit did not open either backup or read credentials. It imported 26 current Narvan bundles offline, copied the reviewed Narvan archive to `var/narvan/archive.sqlite3`, enabled `NARVAN_TOURS_ENABLED=1` while retaining Arand's enablement, installed the repository refresh units, and rebuilt `offer-search-8`: 1,606 products, 2,644 offers, four agencies ready and SQLite `quick_check` OK. The guarded deploy restarted with zero active jobs.

The controller's public authenticated smoke found Tahagasht **847**, Dalahoo **122**, Arand **41**, Narvan **26**, none stale; unfiltered search had **1,036** results, top-20 agency mix **8/6/3/3**, zero warnings, and the public Tours check passed. In a signed Telegram-launch CDP check at 390 px with a parked small window, `initData` passed, the guest state was hidden, the Narvan chip read «نارون اکوتور · ۲۶», Narvan-only search read «۲۶ پیشنهاد از ۱ آژانس», duplicate capacity badges were absent, detail opened, 320 px had no overflow, and there were no console errors or failed requests. These browser/public smoke observations are **controller-supplied**; this change did not repeat them or access Telegram credentials.

Independently, a read-only local `UnifiedTours` meta/search query at 10:08 UTC with both agency flags enabled returned the same current counts, no stale agencies or warnings, 1,036 total results and top-20 mix 8/6/3/3. `systemctl --user show neshan-tour-refresh.timer` reported the timer active, next firing at **12:00:50 UTC**; its completed run is recorded below.

### First scheduled refresh, 12:01–12:24 UTC

The installed timer triggered at **12:01:03 UTC**. The user service exited at **12:24:19 UTC** with `Result=success` and `ExecMainStatus=0`. Its final journal summary was `status=refreshed` with `agencies.narvan=refreshed` (the Narvan run result); Tahagasht, Arand and Dalahoo also reported `refreshed`. This check only read unit state and the final summary; it did not start another refresh or read protected configuration.

A fresh read-only `UnifiedTours` query after service exit found **26 current Narvan offers**, Narvan `stale=false`, and no warnings. Other current counts were Tahagasht **833**, Dalahoo **124**, Arand **42** after their source refreshes. `catalog_meta.search_projection_version` remained **offer-search-8**. The timer remained active with next firing at **18:00:58 UTC**. This verifies the scheduled known-cohort renewal once; it does not prove future timer runs or newly discovered Narvan tours.

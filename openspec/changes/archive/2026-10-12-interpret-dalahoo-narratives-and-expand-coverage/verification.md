# Verification — 2026-10-12

## Delivered

- The developer LLM interpreted all 38 distinct captured daily programs, including the owner’s four examples, rather than using the absence of a parser rule as source unavailability. Traceable day/stay annotations compile into bounded deterministic rules; novel prose or lodging drift is pending semantic review.
- agc-init now mandates active semantic interpretation, per-candidate field/eligibility decisions, source-vs-implementation distinction, coverage accounting and persisted comparison. Parent agc and source quality guidance agree. No recurring runtime LLM inference was introduced.
- Dalahoo normalizer v5 preserves ordered visits/returns, explicit aliases, hotel/eco-lodge/cottage/camp ownership, category-only stays, vehicle nights, fractional duration, stated minibuses/local descriptions and independent execution fields. Coherent foreign per-person group base rates can qualify with partial pricing; no airfare total/quote/inventory is invented.
- All 66 observed type-2 IDs plus foreign 33374/33375 were persisted in isolated raw/catalog databases: 68 validated bundles, 45 current published (43 domestic + 2 foreign), 23 noncurrent, zero pending program reviews in this scope. Older unrelated templates such as 33670 remain pending outside the expansion. Four reported IDs 33375/33374/33612/33675 qualify.

## Source observations and traceability

- `.venv/bin/python scripts/audit_dalahoo_source.py --mode browser --preview --url 'https://dalahoo.com/tourlist.cfm?type=2' --output var/health/dalahoo-type2-investigation`
  - One operator-CDP navigation; native card view showed 66 cards. All IDs matched independent HTTP membership. List/date/card buttons reveal already-loaded content. Safe public traffic only; no booking submitted. Operator tabs preserved.
  - Public summary retained in `tests/fixtures/dalahoo/cdp-narrative-listing.json`; diagnostic capture hash identifies the original sanitized private capture.
- Bounded anonymous HTTP diagnostic collection used existing `DalahooCrawler.refresh(CrawlScope(archive_only=False), CrawlBudget(max_tours=100, delay=.8))`, staged three listings, then sequential `collect_tour` for the 66 type-2 IDs plus two foreign IDs, saving separate public raw archive and validated catalog bundles. Capture driver preserved as `capture-workload.py` beside this record (run from repo root with `PYTHONPATH=.`); original invocation used `/tmp/dalahoo-expanded-capture.py`; log `var/health/dalahoo-expanded-capture.log`, metrics `var/health/dalahoo-expanded/capture-metrics.json`. No production data affected.
- Reproducible normal reprocessing through shared base orchestration:
  `.venv/bin/python -m travel_crawlers.agencies.dalahoo.cli normalize --db var/health/dalahoo-expanded/archive.sqlite3 --catalog var/health/dalahoo-expanded/catalog.sqlite3 --max-tours 100 --force-normalize`
  - Discovered/saved 68, skipped/failed 0, no HTTP requests. Log `var/health/dalahoo-expanded-normalize.log`.
- `.venv/bin/python scripts/verify_dalahoo_provider.py --catalog var/health/dalahoo-expanded/catalog.sqlite3 --output var/health/dalahoo-expanded-cdp.json --skip-listings --id 33374 --id 33375 --id 33612 --id 33675 --id 33385 --id 33558 --id 33623 --id 33667`
  - Eight independent operator-CDP detail navigations: all applicable title, full day-text, hotel count/name, exact-origin, enabled-registration, owned-fare and route-review checks passed. Public captured facts retained in `tests/fixtures/dalahoo/cdp-narratives.json`; preserves both primary wording and original service/condition contradictions. Browser uses owned anonymous context, guards redirects before out-of-scope requests, no POST/private cookies/headers; operator tabs/profile preserved.
- `tests/fixtures/dalahoo/narrative-manifest.json`: 38 safe public semantic fixtures, original source hashes, fixture hashes, URL/time and ownership. `docs/DALAHOO_REVIEW_COVERAGE.json`: all 68 executions and actual reasons. `docs/DALAHOO_NARRATIVE_REVIEW.md`: interpretation/qualification decisions and scope.

## Tests and validation

- `.venv/bin/python -m unittest tests.test_dalahoo_narratives tests.test_dalahoo_provider tests.test_dalahoo_source_audit -v`: **36/36 passed**, final run 1.905s. Includes actual source association, precise chronology/panoramas/returns, foreign partial base, changed-prose/lodging pending states, independent execution values, unpriced/closed/stale/missing data, source conflict, minibuses versus unspecified models, persistence/exact filters, scope/privacy and shared ABC/lifecycles.
- `.venv/bin/python -m unittest discover -s tests -v`: **330 run, 329 passed, 1 skipped**, final 45.765s. Skip is existing opt-in Tahagasht live CDP check; not reported passed.
- `.venv/bin/python /home/sapo/.codex/skills/.system/skill-creator/scripts/quick_validate.py .codex/skills/agc-init`: initial attempt could not import PyYAML in the project venv. No dependency change made. `python` (system environment with PyYAML) ran that validator for `.codex/skills/agc-init` and `.codex/skills/agc`: both **Skill is valid**. Runtime project checks above used `.venv/bin/python`.
- `openspec validate interpret-dalahoo-narratives-and-expand-coverage --type change --strict --no-interactive`: passed.
- `git diff --check`: passed.
- Normal archive/canonical validation results are recorded below after execution.

## Resource observations

Measured with monotonic wall, process CPU and Linux `/proc/self/status` VmHWM in fresh Python processes; excludes shared Chrome and Playwright driver.

| Scope | Requests | Decoded bytes | Wall | CPU | VmHWM |
| --- | ---: | ---: | ---: | ---: | ---: |
| Three listings + 68 details | 71 | 5,171,082 | 251.590s | 4.591s | 85,868 KiB |
| Final offline 68-bundle normalization | 0 | 0 | 2.071s | 1.693s | 61,084 KiB |
| Type-2 browser audit (one navigation) | 1 navigation | Not measured | 9.739s | 0.594s | 64,156 KiB |

HTTP active concurrency 1, pool 2, .8s minimum spacing, 180 requests/600s budget, streamed decoded response cap 4MiB. Rule data is 56,027 bytes, bounded to 128KiB/100 reviewed programs and loaded once. Incremental source/catalog persistence remains separate; no unbounded task list/full archive load, recurring browser, or production LLM call. No total-service/idle memory benchmark was performed; these workloads are not universal peak guarantees.

## Limitations

This is all observed type-2 membership plus two foreign examples, not all Dalahoo tours or inventory. Foreign airfare, exact flight times/numbers, party-specific room/seat availability and final costs remain unknown/indicative as recorded. Real source limitations keep 23 offers noncurrent. Future unreviewed narratives require additional development-time semantic interpretation. Dalahoo remains absent from the deployed Mini App agency selector. No push, deploy or service restart performed.

## Final synchronization

- `openspec archive interpret-dalahoo-narratives-and-expand-coverage --yes`: completed normal validated archive; synchronized one agency-framework and two dalahoo-archive requirements, retaining scenarios and all evidence.
- `openspec validate --specs --strict --no-interactive`: **27/27 passed**.
- Generated canonical trailing blank line removed; final `git diff --check` passed.

## Final owned-membership correction

The first archive was reopened before commit after a synthetic single-cell lodging change reproduced incorrect allocation of both nights to the surviving old label. The complete set of owned stay labels must now match the reviewed set, ignoring exact responsive copies only. One changed cell, another same-category hotel, or an added category remains pending accommodation review. The added regression passed; isolated shared-base reprocessing still saved all 68 bundles with 45 current and no failures. Focused/full checks and normal archive were repeated for this final state.

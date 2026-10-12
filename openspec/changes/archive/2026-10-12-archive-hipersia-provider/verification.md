# Retirement verification — 2026-10-12

- Active shared catalog inspected read-only at `var/travel-catalog/catalog.sqlite3`: zero Hipersia rows in agencies, products, checkpoints, crawl runs and quotes. No migration or deletion was performed. Separate private diagnostic archives retain the 12 successful detail captures and are untouched.
- `.venv/bin/python -m travel_crawlers list --json`: only `tahagasht` is listed.
- `.venv/bin/python -m unittest tests.test_travel_crawlers tests.test_hipersia tests.test_hipersia_lifecycle tests.test_hipersia_relationships tests.test_hipersia_filters tests.test_travel_catalog -v`: 80 passed in 4.092 seconds. The retirement regression exercises shared crawler and catalog gates, direct crawl/normalization rejection before database or HTTP access, and preserved read-only status/verify. Historical normalization and fixture regressions continue to pass.
- `.venv/bin/python -m unittest discover -s tests -v`: 294 tests ran in 39.386 seconds; passed, with one skip. Full output was retained locally at `/tmp/neshan-retire-hipersia-baseline.log`.
- `git diff --check`: passed.
- `openspec validate archive-hipersia-provider --type change --strict --no-interactive`: passed before archive.
- `openspec archive archive-hipersia-provider --yes`: synchronized one modified requirement and archived this change as `2026-10-12-archive-hipersia-provider`.
- `openspec validate --specs --strict --no-interactive`: 26 canonical specs passed after archive. The canonical Purpose was updated to describe retained historical behavior.
- No live Hipersia request, new crawl, CDP/browser visit, deployment or service restart was made. Retirement changes command availability, not source parsing. No new crawler CPU/memory measurements were made; the tested rejection path started zero HTTP clients and zero catalog writes by assertion.
- Concurrent Dalahoo investigation files were left untouched.

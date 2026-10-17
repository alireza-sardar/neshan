# Verification evidence

## Source observation

Observed 2026-10-17 through an owned, immediately parked Playwright context attached to the existing operator Chrome at `http://127.0.0.1:9339`. Only the owned context was closed. Sanitized scope:

| Surface | Evidence |
|---|---|
| Tours hub | 4,487 rendered text characters and 39 tour links |
| Isfahan → Kish dated package | exact 30 Mehr–4 Aban UI, 2 travelers / 1 room, hotel choices, public chunk/result request chain; completed API result contained 65 hotel candidates |
| Russia group tour | two exact future date choices, passenger selection, ordered program/stays/transport, IRR 589,000,000 + USD 1,590 adult double-sharing components |
| Group APIs | current listing query filtered future starts and nonzero capacity; public detail response owned dates, nested rates, price items, program and tables |

No cookie, authorization value or transient search key is retained here. Two qualification-audit route windows with zero results confirmed that a route shell is not availability.

## Bounded live crawl

Command:

```bash
.venv/bin/python -m travel_crawlers.agencies.alibaba.cli crawl \
  --db var/alibaba/archive.sqlite3 --catalog var/alibaba/catalog.sqlite3 \
  --max-requests 120 --seconds 300 --delay 0.9
```

Measured result on 2026-10-17:

| Measure | Result |
|---|---:|
| HTTP requests | 37 |
| decoded response bytes | 1,947,273 |
| retries | 0 |
| peak active requests / pool limit | 1 / 1 |
| elapsed wall time | 36.776 s |
| crawler process CPU | 1.08 s |
| crawler process `VmHWM` | 69,920 kB |
| captured source units | 97 (32 group products, 65 dated hotel rows) |
| current products | 85 (20 group, 65 package) |
| normalized current offer rows | 190 (125 group rate/departure offers, 65 package offers) |
| rejected products | 12 |

Overlapping rejection reasons were `unknown_exact_origin` 10, `unknown_ordered_stops` 2 and `unknown_accommodation_ownership` 4. Rejected observations stayed in the private archive. The measurement covers the crawler process and excludes operator Chrome. It is one bounded current group page and one explicit domestic route/date/party search, not exhaustive Alibaba inventory.

## Fidelity checks

- The Russia fixture produces two exact departures and preserves adult double components as IRR `589000000` plus USD `1590`; it exposes no comparable IRR-only base.
- The Kish fixture keeps source `personPrice` `277647000` IRR separate from source `totalPrice` `555293000`, owns one five-star hotel and preserves `BB` meal code.
- Past group dates, zero source capacity and expired package search contexts remain retained but noncurrent.
- Forced archive normalization replaces the network method with a failing sentinel and still saves successfully, proving zero network requests.
- Projection supplies the Persian registry label, a fixed date and `group_tour`; the default registry gate remains off.

## Preview and final verification

A SQLite online backup copied the shared catalog read-only into `var/alibaba/preview-catalog.sqlite3`; the shared file was not modified. A second bounded refresh wrote Alibaba only into that private copy, and projection rebuild reported 1,545 products, 2,918 indexed offers and ready states for Tahagasht, Dalahoo and Alibaba. That staging refresh used 41 requests, 2,071,638 decoded bytes, zero retries, one peak active request, 43.631 seconds, 4.418 process CPU seconds and 71,492 kB process `VmHWM`.

Private v2 results at capture time:

- meta: Tahagasht 833, Dalahoo 124 and Alibaba 190 current offers, all non-stale;
- Alibaba search: 190 results from 85 current products; 65 package offers and 125 group rate/departure offers;
- places: `کیش · ایران` returned with 86 cross-agency current offers and `روسیه` with four; `مورمانسک` remains visible in route/detail prose but is unresolved in the reviewed shared gazetteer and therefore does not falsely appear as an exact place option;
- the owned parked CDP check made 21 v2 API requests, all HTTP 200, preserved every pre-existing operator tab, and captured 16 screenshots at 390 px across light/dark package cards/details, mixed-currency group cards/details, Kish places, filters and mixed-agency results;
- UI check process: 13.81 seconds, 0.21 CPU seconds, 41,940 KiB peak RSS. Captures and `ui.json` are private under `var/health/alibaba-front/`.

Verification commands and results:

```text
.venv/bin/python -m unittest tests.test_alibaba -v
  9 passed
.venv/bin/python -m unittest tests.test_alibaba tests.test_travel_crawlers tests.test_travel_catalog tests.test_unified_tours_v2 -v
  68 passed
.venv/bin/python -m unittest discover -s tests -v
  539 passed, 1 skipped (optional attached Tahagasht DOM check)
openspec validate build-alibaba-dated-tours --type change --strict --no-interactive
  passed
openspec validate --specs --strict --no-interactive
  29 passed, 0 failed
```

The first baseline attempt exposed that a temporary `.venv` symlink made an existing `git check-ignore` test reject a path beyond a symlink. The untracked worktree-only symlink was removed, the focused test passed, and the complete baseline then passed. No product code changed for that environment issue.

The OpenSpec change remains active until owner/controller preview approval. Production enablement, recurring scheduling, catalog import, service restart, merge and deployment were not performed.

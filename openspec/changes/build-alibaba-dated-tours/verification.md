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
  --max-requests 160 --seconds 600 --delay 0.9
```

Measured result on 2026-10-17:

| Measure | Result |
|---|---:|
| HTTP requests | 47 |
| decoded response bytes | 6,485,215 |
| retries | 0 |
| peak active requests / pool limit | 1 / 1 |
| elapsed wall time | 167.028 s |
| crawler process CPU | 74.458 s |
| crawler process `VmHWM` | 84,328 kB |
| captured source units | 1,505 (32 group products, 1,473 dated hotel rows) |
| current products | 1,493 (20 group, 1,473 package) |
| package windows | 2 complete with results, 4 confirmed empty, 0 failed |
| rejected products | 12 |

Overlapping rejection reasons were `unknown_exact_origin` 10, `unknown_ordered_stops` 2 and `unknown_accommodation_ownership` 4. Rejected observations stayed in the private archive. The measurement covers the crawler process and excludes operator Chrome. It is one bounded current group page plus six exact four-night/two-adult searches at +14 and +28 days for the reviewed Isfahan–Kish, Tehran–Istanbul and Tehran–Dubai routes, not exhaustive Alibaba inventory. The two Istanbul payloads required the documented 4 MiB decoded-response cap; the prior 2 MiB cap failed closed and published neither window.

## Fidelity checks

- The Russia fixture produces two exact departures and preserves adult double components as IRR `589000000` plus USD `1590`; it exposes no comparable IRR-only base.
- The Kish fixture keeps source `personPrice` `277647000` IRR separate from source `totalPrice` `555293000`, owns one five-star hotel and preserves `BB` meal code.
- Past group dates, zero source capacity and expired package search contexts remain retained but noncurrent.
- Forced archive normalization replaces the network method with a failing sentinel and still saves successfully, proving zero network requests.
- Projection supplies the Persian registry label, a fixed date and `group_tour`; the default registry gate remains off.

## Preview and final verification

A SQLite online backup copied the shared catalog read-only into `var/alibaba/preview-catalog-followup.sqlite3`; the shared file was not modified. The bounded refresh above wrote Alibaba only into that private copy. An offline forced renormalization then made zero network requests and stripped source parenthetical country suffixes from city identities before projection. The final projection rebuild reported 2,953 products, 4,323 indexed offers and ready states for Tahagasht, Dalahoo and Alibaba.

Private v2 results at capture time:

- Alibaba meta/search: 1,598 current offer rows from 1,493 current products; the count includes group departure/rate alternatives and dated hotel rows;
- `استانبول · ترکیه` appears in places and exact selection returns Alibaba packages; route-seed binding and parenthetical cleanup keep source route identity exact;
- the Russia detail rendered four source-distinct choices (double/single occupancy for each of two dates), put toman before dollars for both mixed choices and emitted no empty trailing separator;
- the owned parked CDP check made 30 v2 API requests, all HTTP 200, preserved every pre-existing operator tab, and captured 16 screenshots at 390 px across both themes, package/group cards and details, Istanbul places, filters, and Tahagasht/Dalahoo regression cards;
- UI check process: 12.45 seconds, 0.27 CPU seconds, 44,832 KiB peak RSS. Captures and `ui.json` are private under `var/health/alibaba-front/`.

Verification commands and results:

```text
.venv/bin/python -m unittest tests.test_alibaba tests.test_tour_refresh_deployment tests.test_unified_tours_v2 -v
  49 passed
node tests/unified_tours_ui.test.cjs
  passed
.venv/bin/python -m unittest discover -s tests -v
  542 passed, 1 skipped (optional attached Tahagasht DOM check)
openspec validate build-alibaba-dated-tours --type change --strict --no-interactive
  passed
openspec validate --specs --strict --no-interactive
  29 passed, 0 failed
```

The first baseline attempt exposed that a temporary `.venv` symlink made an existing `git check-ignore` test reject a path beyond a symlink. The untracked worktree-only symlink was removed, the focused test passed, and the complete baseline then passed. No product code changed for that environment issue.

The OpenSpec change remains active until owner/controller preview approval. Production enablement, recurring scheduling, catalog import, service restart, merge and deployment were not performed.

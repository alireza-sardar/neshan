# Hipersia acceptance — 2026-10-11

## Delivered

Registered `hipersia` as a BaseTravelCrawler provider. Added scoped anonymous
pooled HTTP collection, private immutable SQLite snapshots/facts/checksums,
per-list membership, retryable collection state, read-only status/integrity
checks, shared normalization/checkpoints and crawl/status/verify/normalize
commands. No new dependency, browser launch, deployment, service restart or
Mini App publication was needed. Existing agency contracts remain unchanged;
unrelated concurrent Tahagasht changes were preserved.

## Source observations

Playwright attached to the existing known-profile Chrome on
`http://127.0.0.1:9339` using BrowserLane. One owned page at a time; pre-existing
operator tabs survived every completed audit. Final reproducible audit:

```bash
PYTHONPATH=. .venv/bin/python scripts/audit_hipersia.py --output var/hipersia-acceptance/cdp
```

Final capture began `2026-10-11T14:52:18.311986+00:00`. Native lists menuId=5
and 7 each displayed six records, six actual article cards and no pagination
links. The GET search form selected public menu categories. Homepage tour-tab
interaction produced GET `/ajax/service?cf_2400=تور و گشت` HTTP 200; full list
documents were also HTTP 200. Detail documents required no relevant API to
supply the observed tour facts. Anonymous HTTP independently supplied equivalent
titles, price cells and authored sections, ignoring presentation whitespace.
Full rendered body comparison initially differed due to script-generated jump
navigation and blank-table display; those presentation differences do not supply
tour facts and are excluded from the authored-section comparison.

| Service | Independently observed/matched facts |
| --- | --- |
| 90907 Brazil | Two unlabeled per-person IRR+dollar rows; 12 program days; explicit 1401 historical departure; four ordered stays |
| 109102 China | No priced row; nine program days; four nights each at named 4-star Beijing/Shanghai hotels |
| 92431 Iran group | 14 program entries; Tehran → Kashan → Isfahan → Yazd → Shiraz; flexible `با شما` date |
| 111689 Rey | Narrative day program; flexible date; $45 price; irrelevant bank table excluded |
| 119012 Shiraz | Source requests choosing three days from six excursions; candidates/selection text retained, chosen route unknown |
| 92388 Iran classic | 14 entries with repeated source day labels; ordered city stays and repeated Tehran visit retained; generic airport hotel not a city |
| 90944 Peru | 16 days; explicit stay markers including `اقامت لیما`; revisits retained; connecting flights not inferred as stays |
| 90945 Baikal | No published daily program; itinerary remains empty; historical schedule retained |

Private audit JSON/HTML is under `var/hipersia-acceptance/cdp/`. Sanitized source
fixtures are tracked under `tests/fixtures/hipersia/`; they exclude scripts,
forms, event/data attributes, rating identity and bank tables. No private headers,
cookies, opaque session identifiers or deployment credentials were retained.
Robots observations disallow `/rasa` and `/tools`; routine collection requests no
assets or booking/order actions. Public service sitemaps mix visas/tours and are
outside the initial discovery completeness claim.

An initial native Playwright click failed because the owned tab had an unsuitable
viewport. The owned tab was closed, the existing Chrome remained intact, and
the observed event-handler click succeeded on a viewport-sized owned page.
Later audits used that established strategy. This was an investigation failure,
not an omitted live check.

## Collection, resource and resume checks

All live collection used a diagnostic archive/catalog, not customer checkpoints:

```bash
.venv/bin/python -m travel_crawlers hipersia crawl --db var/hipersia-acceptance/archive.sqlite3 --max-tours 2 --workers 2 --delay 0.8
.venv/bin/python -m travel_crawlers hipersia crawl --db var/hipersia-acceptance/archive.sqlite3 --workers 2 --delay 0.8
.venv/bin/python -m travel_crawlers hipersia crawl --refresh --db var/hipersia-acceptance/archive.sqlite3 --workers 2 --delay 0.8
```

- Cutoff: exit 2/partial, two details saved, ten pending, five requests, 332,477
  response bytes, 12.016 seconds, 0.070 CPU seconds. Successful records remained.
- Resume: exit 0, ten details saved/two skipped, 13 requests, 1,071,254 bytes,
  18.624 seconds, 0.225 CPU seconds. No detail failure.
- Final full selected-list refresh: exit 0, all 12 saved, 15 requests (robots +
  two lists + 12 details), 1,252,177 response bytes, max concurrency two, start
  delay 0.8 seconds, **19.385 seconds**, **0.272 CPU seconds**, **64,536 KiB peak
  process RSS (63.0 MiB)**, measured via Linux `/proc/self/status` VmHWM.

The first two resource probes exposed an inherited tool-runner `ru_maxrss` of
1,970,556 KiB even for a minimal Python process whose VmHWM was 12,132 KiB.
Those earlier peak counters are invalid as crawler-memory measurements. The
collector now reports the exec-reset Linux VmHWM, or explicitly labels the
platform fallback limitation. Measurements exclude operator Chrome and are
workload-specific, not universal performance guarantees.

Bounds: workers 1–4, >=0.5-second global pacing, three transient attempts,
30-second request timeouts, 2-MiB response cap, 20 pages per list, 2,000 selected
details per run, at most worker-count active bodies/tasks. Resume budgets select
pending/failed work so completed records do not prevent progress. Writer locking
and read-only status/checks protect active archives. Tests exercised body caps,
robots fail-closed behavior, transient 503/429 retries, failed detail retry,
partial inventories, preservation of previous evidence and live failed events.

Independent comparison assertions passed for both list service-ID sets and all
eight detail templates. `var/hipersia-acceptance/comparison.json` records the
results and normalized output. Final v2 offline import saved 12 validated
products; a second import skipped all 12 with HTTP construction patched to fail.
It produced 10 departure records, four named hotels/four stays, eight transport
options, 25 published/unknown offers, 24 sources and 210 field evidence records.
Archive integrity passed for 30 immutable snapshots; catalog validation,
association/projection checks, source/version hashes and search rows all passed
for 12 bundles. Normalizer-version change and per-item retry are also tested.

## Automated verification

```bash
.venv/bin/python -m unittest tests.test_hipersia tests.test_travel_crawlers tests.test_travel_catalog -v
.venv/bin/python -m unittest discover -s tests -v
git diff --check
openspec validate add-hipersia-crawler --type change --strict --no-interactive
```

Final focused checks: **46 passed**, 0.756 seconds. Full isolated suite: **220
tests**, 28.914 seconds, **OK with one skipped optional Tahagasht DOM test**
(`TAHAGASHT_TEST_CDP` unset). This skip does not replace or affect Hipersia's
separate live CDP acceptance. Full suite preceded the final provider reuse/scope
guards; the final focused suite verified those guards and all Hipersia/common
registry/catalog contracts. Logs are private diagnostics under ignored
`var/hipersia-acceptance/`. Diff whitespace and strict change validation passed.

## Limits and completion

Coverage is the two observed native tour inventories, not every tour ever
published or the entire website. English duplicates, sitemap-only historical
services, booking, date/party quotation, inventory, room/child rates and Mini App
publication remain outside scope. Published historical schedules and price
contradictions in free-form notes remain preserved; no SEO year, rate context,
named hotel or availability is invented. The three-of-six itinerary is not a
fixed six-day trip; repeated source labels are flagged. `currently_offered` stays
unknown, capacity unknown and confirmation required.

`openspec archive add-hipersia-crawler --yes` completed through normal validation
and synchronization, creating `openspec/specs/hipersia-archive/spec.md` and
preserving all artifacts at `openspec/changes/archive/2026-10-11-add-hipersia-crawler/`.
The generated Purpose placeholder was replaced with the reviewed provider
purpose. `openspec validate --specs --strict --no-interactive` passed **26/26**
canonical specifications. No validation or synchronization bypass was used.

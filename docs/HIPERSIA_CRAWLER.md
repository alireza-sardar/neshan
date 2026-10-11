# Hipersia crawler

`hipersia` implements the shared `BaseTravelCrawler` contract. It collects the
public outbound (`menuId=5`) and inbound Iran (`menuId=7`) tour lists and their
numeric service detail pages. On 2026-10-11 those lists displayed six tours each.
This scope excludes visas, embassy appointments, standalone hotels/flights,
English duplicates, sitemap-only historical services and booking flows.

```bash
# Resume; successful details do not consume the new-detail budget.
.venv/bin/python -m travel_crawlers hipersia crawl --max-tours 20
# Recheck successful details as well.
.venv/bin/python -m travel_crawlers hipersia crawl --refresh
.venv/bin/python -m travel_crawlers hipersia status
.venv/bin/python -m travel_crawlers hipersia verify
# Offline, resumable shared catalog import.
.venv/bin/python -m travel_crawlers hipersia normalize
```

Archive default: `var/hipersia/archive.sqlite3`. `--db` overrides it on archive
commands; `--archive-db` overrides it on normalization. `TRAVEL_CRAWL_DATA_DIR`
selects the shared data root. The normalized catalog remains separate at
`var/travel-catalog/catalog.sqlite3`, or `--catalog PATH`. Status and verification
open existing archives read-only. Missing archives return an error without
creating one. Help and provider identity access perform no collection.

Routine collection uses pooled anonymous HTTP and server-rendered HTML. Known
Chrome/CDP observation established the source contract, including the homepage
tour-tab GET `/ajax/service?cf_2400=تور و گشت`; no browser fallback is needed for
the observed collection templates. Public robots disallow `/rasa` and `/tools`;
the crawler does not download assets or follow booking/order actions.

Workers default to two (allowed 1–4), request-start delay to 0.8 seconds (minimum
0.5), request timeout to 30 seconds and attempts to three for transient errors.
Responses are capped at 2 MiB, lists at 20 pages each and new details at 2,000 per
run. `--max-tours`, `--max-seeds`, `--workers`, `--delay` and explicit native-list
`--seed URL` provide tighter limits. Only observed same-menu paging links are
followed; cycles are deduplicated and count mismatches retain partial status.
Exit 2 indicates partial/error/budget-limited collection or failed verification.
Reports include request/byte counts, concurrency, elapsed/CPU seconds and peak
RSS. On Linux RSS uses `/proc/self/status` VmHWM; other platforms report their
`getrusage` measurement limitations.

The private archive stores immutable sanitized public HTML/facts, their hashes,
collection checkpoints, per-list membership and run reports. Forms, scripts,
event/data attributes, rating identity and bank-account tables are excluded.
Failures retain last successful evidence and retryable work. Empty or incomplete
inventories do not erase details; complete inventory absence means unlisted,
never sold out. Shared normalization uses independent base checkpoints and
skips unchanged input with the same normalizer version.

Mappings include ordered daily/narrative programs, explicitly evidenced route
locations, labeled origins, explicit named hotel-night clauses, transport text,
services, cancellation/policy text and source evidence. Unmapped facts remain in
public raw sections. Repeated visits stay in order. Ambiguous narrative locations
are retained as text. Missing years, hotel/rate configurations and inventory
remain unknown. Explicit past Jalali departures remain historical; SEO title
dates cannot supply departure years.

Price rows remain separate, including unlabeled alternatives. Explicit per-person
table headers establish charge basis; list advertisements retain starting-price
semantics and unknown traveler/room basis. IRR and source dollar components are
never summed or converted into a fabricated total. China currently publishes no
price row. Offers require agency confirmation, have unknown capacity and do not
establish live inventory. `currently_offered` remains unknown; this implementation
does not publish Hipersia offers into the Mini App. Exact date/party quotes, room
and child/infant rates are unsupported.

Development/debugging observation must continue through the existing known
Chrome/profile with Playwright/CDP and the shared browser lane:

```bash
PYTHONPATH=. .venv/bin/python scripts/audit_hipersia.py
```

This creates one owned page, records public semantic traffic and representative
DOM facts, closes its page/listener and preserves Chrome/operator tabs. Outputs
are private under ignored `var/hipersia-audit/`. It audits two lists and eight
detail templates; it does not book or quote. Fixtures are sanitized snapshots
under `tests/fixtures/hipersia/`. Tests:

```bash
.venv/bin/python -m unittest tests.test_hipersia tests.test_travel_crawlers tests.test_travel_catalog -v
```

The archived `add-hipersia-crawler` OpenSpec verification records acceptance,
resource measurements, failures and limitations. Selected-list completeness is
not exhaustive website coverage or booking inventory confirmation.

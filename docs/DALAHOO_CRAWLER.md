# Dalahoo provider: scope and qualification

Implemented `DalahooCrawler` inherits `BaseTravelCrawler` and registers `dalahoo` with
`crawl`, `normalize`, `status`, `discover`, `qualify`. It uses anonymous pooled HTTP and deterministic
source parsing. Imports, identity and help do not connect to HTTP, Chrome or SQLite.
No live quotation, passenger submission, seat inventory or final foreign total is
implemented. Dalahoo participates in the agency-neutral unified Tours v2 search;
published offers still require agency confirmation.

## Commands and ownership

```bash
.venv/bin/python -m travel_crawlers dalahoo crawl --max-tours 25 --max-requests 180
.venv/bin/python -m travel_crawlers dalahoo normalize --max-tours 25
.venv/bin/python -m travel_crawlers dalahoo status
# Refresh listings and all sitemap maps; do not collect trip details:
.venv/bin/python -m travel_crawlers dalahoo discover --max-requests 30 --seconds 120
# Examine the entire discovered cohort in bounded, resumable invocations:
.venv/bin/python -m travel_crawlers dalahoo qualify --max-tours 0 --max-requests 500 --seconds 1200
# Routine six-hour current-offer refresh, covering only the three primary listings:
.venv/bin/python -m travel_crawlers dalahoo crawl --listed-only --max-tours 180 --max-requests 200 --seconds 1200 --delay 0.8
# Shared catalog import accepts the same separate raw archive:
.venv/bin/python -m travel_crawlers catalog import dalahoo --archive-db /path/to/archive.sqlite3
```

Use `--db` and `--catalog` to choose isolated paths; defaults are
`var/dalahoo/archive.sqlite3` and the existing shared catalog. `TRAVEL_CRAWL_DATA_DIR`
changes these roots. `--url https://dalahoo.com/trip.cfm?id=33417` restricts detail
work, while the three primary listings are still refreshed. `--force-refresh`
bypasses the 24h detail reuse; normalizer version changes reprocess retained facts.
Archive-only normalization enumerates captured units, keeping uncaptured candidates
pending for live resume. Explicit uncaptured archive requests fail honestly.
`qualify` prioritizes due candidates after discovery, persists a dated decision for
each examination, and returns 2 while the cohort is incomplete. Repeat bounded
invocations sequentially against an archive. Do not run concurrent writers against
the same SQLite archive. `status` reports discovered, examined, due, normalized and
decision-state counts separately. Fresh completed decisions reuse their captures;
failed examinations require explicit bounded retry with `--url`/`--force-refresh`.

### Scheduled primary-listed refresh

`scripts/refresh_telegram_tours.py` invokes the `--listed-only` crawl when the
registry marks Dalahoo Tours-enabled. The six-hour user timer retains its Maps-job
deferral and runs the agencies independently. The scope still refreshes the three
primary listings and checks the cached sitemap inventory, but fetches or reuses
details only for the fresh primary-listed IDs; historical sitemap-only details
remain for separate bounded `qualify` work. The normal 24-hour detail cache is
reused until it expires. Do not pass `--force-refresh` on the routine timer path.
Each processed candidate carries the newly checked listing time into the catalog,
even when its detail capture is still valid. A nonzero command outcome means a
candidate failed or the listed, request or time budget was exhausted; the timer
reports Dalahoo `source_failed` without undoing other agencies' completed refreshes.

The configured bounds are **180 listed candidates, 200 HTTP requests, 1,200 seconds
and at least 0.8 seconds between starts per run**. The observed 2026-10-13 archive
had 137 listed IDs before refresh and 120 after the source's next listing check.
A full 180-detail run plus three listings, robots and seven
maps would admit at most 191 requests. Four six-hour runs cap admission at **800
requests and 4,800 seconds per day**; actual traffic is lower while detail and
sitemap caches are valid. If the listed cohort grows beyond 180, the run must
report incomplete coverage and the budget must be reviewed, not silently treated
as success. The CLI and catalog use their normal archive/catalog defaults unless
explicit paths are supplied; this refresh does not restart the Telegram service.
After a normalizer-only change, `normalize --max-tours 0 --force-normalize`
reprocesses captured facts without HTTP. Extraction changes that need DOM
boundaries require fresh detail captures first; old parsed captures do not
contain that structure. Normalization cannot examine uncaptured candidates.

### Repairing icon-separated daily descriptions

Extractor `dalahoo-dom-3` retains source-ordered display lines for each
itinerary `.dish` and normalizer `dalahoo-normalizer-8` joins them with
newlines for the generic Tours detail. The original flattened daily text,
including source decorative `=`, remains in the raw source evidence and
semantic-review fingerprint. An icon followed by `= اتوبوس` produces a
separate `اتوبوس` display line; an ordinary equals sign in prose remains
literal. The existing v2 detail CSS displays newline boundaries.

Previously persisted parsed captures lack these boundaries. During an
approved deployment, take a catalog/archive backup and refresh the evidenced
current Dalahoo detail URLs, passing the same archive and catalog paths used
by the service. Prefer one bounded invocation for the selected cohort so the
three listings and sitemap inventory are not needlessly refreshed for every
tour. Pass repeated `--url` arguments, set `--max-tours` to the selected
URL count and choose a request/time budget covering discovery plus that count.
This one-URL form shows the flags:

```bash
.venv/bin/python -m travel_crawlers dalahoo crawl \
  --db /path/to/dalahoo/archive.sqlite3 \
  --catalog /path/to/catalog.sqlite3 \
  --url 'https://dalahoo.com/trip.cfm?id=PUBLIC_ID' \
  --max-tours 1 --max-requests 180 --seconds 600 --force-refresh
```

The crawl command both recaptures and normalizes through the shared catalog
write path; it incrementally replaces that product's v2 search projection.
Check the command's saved/skipped/failure events and request, CPU and memory
metrics, then inspect sampled persisted `itinerary_days` and source evidence.
Resume only the remaining or failed URLs sequentially within the stated
request/pacing budget. If a refreshed archive capture exists but catalog normalization was
interrupted, run the matching bounded `normalize --url ... --force-normalize`
invocation. Running `normalize --force-normalize` on an old `dalahoo-dom-2`
capture alone preserves its old flattened description and does not repair it.

No search-projection schema version change is required for itinerary-only text.
If a separate import path bypassed incremental projection writes, or the
projection version/check is stale, run
`.venv/bin/python scripts/rebuild_tour_search.py --catalog /path/to/catalog.sqlite3`
after catalog normalization and verify the v2 detail/search endpoints before
enabling traffic. These are deployment instructions; this change did not
write the shared catalog or restart the service.

Library callers use `async with DalahooCrawler(...)` or await `aclose()`. The shared
catalog CLI closes provider resources in a `finally` block. Raw observations,
content-addressed capture history and pending frontier stay in the agency database;
normalized entities, evidence and orchestration checkpoints stay in the catalog.
Library qualification callers acknowledge `saved`/`skipped` shared events through
`crawler.catalog_persisted(event.tour_id)`; the CLI does this automatically. An
assessment written before a failed/interrupted catalog write remains due.

## Primary discovery seeds

The three main Persian tour listings are:

| Seed | Observed source scope |
| --- | --- |
| [tourlist.cfm?type=1](https://dalahoo.com/tourlist.cfm?type=1) | Foreign tours |
| [tourlist.cfm?type=2](https://dalahoo.com/tourlist.cfm?type=2) | Domestic tours |
| [tourlist.cfm?type=3](https://dalahoo.com/tourlist.cfm?type=3) | One-day and short experiences |

These entry points were mapped in the [source audit](DALAHOO_SOURCE_AUDIT.md#1-discovery-map)
and compared with HTTP discovery in the dated [operator CDP capture](../tests/fixtures/dalahoo/cdp-semantics-final.json).
The provider already refreshes all three during live discovery, including with
an explicit detail URL. It deduplicates dated trip IDs while retaining every
owning listing URL, and commits replacement membership only after all three
listings succeed. View switches reveal loaded cards.

All-seed discovery does not mean all-seed detail qualification. The latest
[narrative review](DALAHOO_NARRATIVE_REVIEW.md) processed all 66 observed type-2
executions plus two foreign examples; it did not qualify every type-1/type-3
candidate. These captures are dated evidence, not present inventory guarantees.

### Sitemap discovery coverage

Live discovery now checks `robots.txt` and the default sitemap, follows declared
roots and every in-scope index child/URL set, and retains a resumable map frontier.
The discovery-only command returns nonzero for incomplete/unavailable sitemap
coverage. Status reads coverage without collection or state mutation. Completed
inventories reuse a 24h freshness window; interrupted inventories resume successful
map checkpoints, while `--force-refresh` starts a new inventory. Primary listings
continue to refresh independently, atomically after all three succeed.

The 2026-10-12 verification found seven maps (one index, six children), 3,670 leaf
URL records and 3,669 unique URLs, including 800 trip IDs. The three listings had
139 other trip IDs: 939 combined candidates, zero overlap. The sitemap's highest
trip ID was 32968; it omits the current listed executions. Indexed old departures
and visa/services remain research candidates, not current offers. Primary-listed
candidates receive priority; listing omission from the sitemap never removes
their independently qualifying evidence. That discovery verification did not
examine all 939 details; the subsequent candidate qualification is tracked separately.

Map ownership/checksum/time and exact candidate URLs survive raw and normalized
source observations (normalizer v6). The sitemap tables are additive and separate
from positive listing membership; raw captures and normalized catalog stay separate.
Ordinary anonymous crawl retains one active request, pool 2, ≥.8s spacing and a 4MiB decoded
response cap, with bounded gzip/XML parsing and pre-request redirect scope checks.
Traversal limits are 128 maps, 100,000 loc records and 10,000 trip IDs; only three
inventory generations are retained. SQL-backed deduplication handles index cycles
and host aliases by source trip ID; references stream in batches of 50. Failed or
budget-limited maps report partial coverage, retaining resumable work. No accessible
root reports unavailable; sitemap `lastmod` never implies availability.

## Source ownership and supported publication

Positive primary membership reads only `#moreInfo .trippack` in types 1/2/3,
deduplicated by dated trip ID. Sitemap/navigation/related execution rows are not
active membership. Sitemap trip IDs separately extend discovery candidates. All three
listings must parse successfully before replacing membership. View toggles reveal
already-loaded cards; recurring collection does not request each view separately.

Primary `article.tour .tripline` identity must match the requested ID. Labelled
`.inaglance .right .row` facts retain exact source locations and date ownership.
Every `.itinerary .eachday` retains every `.dish` activity block in order. Related
execution IDs never replace the primary departure, price or route.

Foreign `#tb_hotel` rates bind one complete fixed accommodation option containing
all `.tb_second` members, their individual city/stars/nights and display order.
DOM hotel order is not chronological travel order. Partial membership leaves rates
unbound. Additional airfare is indicative, separate and excluded from the package
rate; currencies are never summed into a fabricated total. Unavailable children
are unpriced/unavailable rather than zero. Daily meal tables and responsive repeated
hotel labels do not duplicate hotels or nights. Fractional days remain original
text/extra metadata; explicit hotel and vehicle nights remain distinct.

Current publication now includes the two original day/event rules and 38
reviewed domestic/foreign narrative programs. See the [semantic review and exact
coverage](DALAHOO_NARRATIVE_REVIEW.md): all 66 observed type-2 executions plus two
owner-named foreign examples were processed; 45 published offers qualified in
that dated isolated capture. Novel/changed programs remain `needs_semantic_review`,
not source unavailable. Actual source fields and negative gates stay independent
for every execution. This is bounded observed coverage, not site-wide inventory.

Current offers require same-ID fresh listing and detail evidence ≤24h, future
explicit departure, enabled registration and available/limited source status,
exact origin, qualified complete route, applicable transport/accommodation and a
coherent domestic per-person fare or labelled foreign hotel-group base rates with
explicitly additional indicative airfare. Foreign prices remain partial; no final
total is synthesized. Closed/disabled/past, missing-year, conflicting dates and
ambiguous/unknown fare meaning reject publication. Registration counts
are not available seats. Every offer requires agency confirmation. Cultural venue,
reception/start and end labels observed in the rendered browser are aliases of the
same public source-owned facts; arrival instructions remain separate from the
exact venue name. The title “بلوچستان” does not create a trip to Baluchistan.

Services, optional charges, hotel substitutions, age restrictions, restaurant
credit and single-room supplements remain in original owned narratives/policies;
no automatic discount or supplement pricing is advertised. Published airline descriptions remain in their original transport text; no airline
code, flight number, arrival time or unsupported hotel-specific meal context is
inferred.

## Post-discovery candidate qualification

Normalizer v7 adds 49 traceable reviewed day/urban/onsite programs to the 38 earlier
narrative reviews. Complete source fingerprints gate their reuse; each execution
retains its own date, boarding origin, fee and registration state. The developer
reads and maps explicit program claims; production collection makes no LLM calls.
See the [qualification evidence](DALAHOO_CANDIDATE_QUALIFICATION.md).

Explicit Tehran/Karaj alternatives become separate offer/departure/transport
associations with the source-owned boarding time and shared execution fare. A
missing second boarding time remains unknown. Walking and onsite events retain
their applicable mode or explicit absence of vehicle travel. Story geography,
architectural comparisons and optional excursions do not become mandatory stops.
Explicit returns remain in order, including repeated visits.

Free registration is a known zero base fee. Cinema Azadi's additional unpriced
ticket makes its price partial; a zero final total is not advertised. Contestant
menu credit, free spectators and prizes remain distinct from contestant admission.
Future “fare will be announced” pages stay source-incomplete. Conflicting venues
stay excluded. Brand-only Isuzu and walks without explicit mode evidence remain
unknown rather than being guessed from icons or geography.

The additive `qualification` table records source/membership checksums, capture
and check times, version, status, reasons and catalog acknowledgement. Explicit
past/service/disabled states can reject a historical candidate independently of
unreviewed route facts. Missing primary membership is source-incomplete for current
qualification, not stale detail evidence. Safe public redirects to retired
destination/replacement pages are recorded without following or inventing a tour.
Failures, stale facts and prospective unreviewed programs prevent completion.

Qualification uses bounded precollection, pooled HTTP and shared request pacing.
It admits at most four references/active requests, pool four, and awaits the entire
batch before yielding. Every request start still shares ≥.8s pacing. Ordinary crawl
remains single-request collection with pool two. Decisions/captures persist
incrementally; no task fanout scales with cohort size. Published approvals require
agency confirmation and are not seat inventory. Local database acceptance does
not enable Dalahoo in the deployed Telegram selector.

## Initial restricted acceptance, 2026-10-12

The following records the original implementation before the narrative correction.
Current expanded behavior and later checks are in [the narrative review](DALAHOO_NARRATIVE_REVIEW.md).

The [fixture manifest](../tests/fixtures/dalahoo/manifest.json) links 12 sanitized
HTTP captures to timestamps, fixture hashes and minimal actual source HTML. The
HTML excludes private forms/input values, scripts, bank/review regions, unrelated
assets and external/tracking links; unrelated comparison-button text is omitted.
JSON retains labelled facts, owner selectors, cardinalities and original public
narratives. Safe HTML reproduces the parser groups in fixture tests.

| Source ID | Fixture and independent browser evidence | Outcome |
| --- | --- | --- |
| 33417 | `detail-33417.*`, CDP row 33417 | Current; 2026-10-16 04:30 Tehran local; 3,500,000 toman/person; Argentine meeting point → Firuzkuh → Shirgah → Branjestan forest/lake; explicit Tehran return |
| 33617 | `detail-33617.*`, CDP row 33617 and targeted final recheck | Current onsite Sadr Azam event in Tehran; 2026-10-20 19:00; 3,400,000 toman/person; 1.5m restaurant credit is not an added fare |
| 33612 | `detail-33612.*`, CDP row 33612 | Noncurrent pending complete route; 3.5 days retained; one vehicle night and two nights in stated five-star Il Goli hotel; 19,550,000 toman/person |
| 33670 | `detail-33670.*`, CDP row 33670 | Noncurrent pending complete route qualification; source-origin Dulab cemetery, walking, 950,000 toman/person retained |
| 33375 | `detail-33375.*`, CDP row 33375 | Noncurrent partial foreign fare/route; six hotels own shared 1,000/1,400/950 USD room rates plus airfare; approximate airfare 70m toman retained separately |
| 33374 | `detail-33374.*`, CDP row 33374 | Noncurrent partial foreign fare/route; four hotel members and five traveler rate labels retained |
| 33372 | `detail-33372.*`, CDP row 33372 | Noncurrent; fresh detail lacks rate table/registration; absent from new foreign listing; older audit's hotel/rate data is not borrowed |
| 31359 | `detail-31359.*`, CDP row 31359 | Historical past departure; no restored availability from recommendations |
| 19260 | `detail-19260.*`, CDP row 19260 | Visa/service, not an active tour |

[CDP evidence](../tests/fixtures/dalahoo/cdp-semantics-initial.json) covers the three
listings and all nine details, with per-row timestamps/checksums. It retains the
initial cultural wording mismatch transparently. The [final venue check](../tests/fixtures/dalahoo/cdp-venue-final.json)
passes after exact venue-name normalization and records the observed alternate
labels. The [final full comparison](../tests/fixtures/dalahoo/cdp-semantics-final.json) repeats three listings and nine details with the hardened redirect guard. This was an owned anonymous context on the existing loopback operator
Chrome; operator tabs/profile were preserved. The earlier quote-selector check
used counts 1/2 and online/reserve modes, without submitting. Local domestic totals
changed; temporary reserve displayed `-`; no quote/inventory API was observed within the public read-only scope. Booking/private endpoints were blocked; this does not prove those endpoints lack inventory operations.

The live implementation workload examined **nine details** after complete bounded
three-listing refresh: **141 distinct listing candidates**, nine valid persisted
bundles, **two current**, seven noncurrent, zero collection/normalization failures.
Counts can change and are not exhaustive inventory or 141 bookable tours. The older
audit's 146 candidates was an earlier observation. Isolated databases and logs are
under ignored `var/health/dalahoo-qualified/` and `var/health/dalahoo-*.log`.

## Resource evidence and bounds

Fresh Python process measurements from CLI `time.monotonic`, `time.process_time`
and Linux `/proc/self/status` VmHWM (shared Chrome excluded):

| Workload | Requests | Decoded bytes | Wall | Python CPU | Peak Python RSS |
| --- | ---: | ---: | ---: | ---: | ---: |
| Forced refresh of nine details + three listings | 12 | 1,454,193 | 17.628s | 0.941s | 75,720 KiB (73.95 MiB) |
| Warm listing refresh + nine reused details | 3 | 972,116 | 4.197s | 0.645s | 72,324 KiB (70.63 MiB) |

Both used one active request, pool limit two and 0.8s minimum spacing. No browser
runs in recurring collection. Default transport budget is 180 requests/600s, hard
configuration bounds 500 requests/1200s, five requests per redirect chain, 30s requests and 4 MiB
decoded body. Streaming enforces bytes before parsing. Parser limits are 100k nodes/
150 levels, discovery ≤500 IDs, raw grouped payload ≤512 KiB, and frontier snapshots
≤501 lightweight IDs/URLs. No unbounded task fan-out, cache or in-memory raw archive.
Pacing waits are bounded by remaining runtime; no POST, booking or automatic retries.
HTTP and SQLite are closed after the CLI; object imports/idle identity start no tasks.
These measurements cover these runs, not a universal peak or the whole service.

See the [implementation verification](../openspec/changes/archive/2026-10-12-implement-dalahoo-qualified-provider/verification.md) for exact test commands,
results, diagnostic hardening, limitations and normal synchronization history.

## Diagnostic privacy and navigation

All retained card/season URLs, actions and select values use published numeric URL
keys and known registration/count allowlists. Unexpected values are omitted, not
retained in a raw fallback. Booking actions are metadata only. Document/XHR/fetch
requests validate scope before `route.fetch(max_redirects=0, max_retries=0)`, and
all redirects are aborted without forwarding their Location to the browser. This
is conservative: diagnostics also refuse in-scope redirects. Owned contexts block
service workers. Regression tests cover redirect status codes, no fetch for
out-of-scope URLs, oversized response cleanup and accepted response disposal.
Playwright buffers this diagnostic fetch before the retention cap; the recurring
HTTP collector enforces its byte cap while streaming.

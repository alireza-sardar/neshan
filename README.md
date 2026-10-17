# Neshan search through Chrome CDP

**Project specifications and change workflow:** [capability index](openspec/README.md),
[OpenSpec workflow](docs/OPENSPEC_WORKFLOW.md), and [repository rules](AGENTS.md).
Every new feature or system change must create or update its OpenSpec artifacts
before implementation.

## Repository

The private GitHub remote is [alireza-sardar/neshan](https://github.com/alireza-sardar/neshan).
Clone with `git clone git@github.com:alireza-sardar/neshan.git` or
`git clone https://github.com/alireza-sardar/neshan.git` using authorized GitHub access.

Local `.worktrees/`, `.venv/`, `.env*` and `var/` are ignored. Runtime archives,
normalized catalogs and other databases belong in private `var/` and are never
committed. The deployment environment file stays outside the repository at
`~/.config/neshan-telegram/bot.env`; never commit that file or its contents.
Deployment checks require this controller-configured entry (placeholder only):

```text
TELEGRAM_DEPLOY_TEST_USER_ID=<deployment-test-user-id>
```

There is no source-code or `MINIAPP_TEST_USER_ID` fallback. Missing or invalid
configuration stops the checks before live work; the configured value is never printed.

**Google Maps connector:** see [Google Maps usage](docs/GOOGLE_MAPS.md) for the
new `google-maps-search` CLI and local API. It uses the same operator Chrome,
with separate Google checkpoints and a provider-specific UI transport.
Google full mode collects pricing, hours, service/accessibility attributes,
menu items, photo records, and expanded original/translated reviews, with
independent resumable enrichment jobs and per-collection completeness reports.
Google results support explained reputation, review-visibility and nearby
ranking. Use `google-maps-rank` to reorder an existing Google export offline;
see [ranking usage and score definitions](docs/GOOGLE_MAPS.md#ranking-version-07).
It also supports [global country/region coverage](docs/GLOBAL_GEOGRAPHY.md):
`--country US --state California`, `--country Canada --province Ontario`,
and `--country all`, with offline country and main-region catalogs.

A Python library, CLI, and local HTTP API for discovering related locations across
**Iran by default**, then enriching their public business information. It attaches
to your running Chrome on `127.0.0.1:9339`, captures a real UI search, and performs
read-only requests inside that browser origin. Cookies, browser identities, and
authorization headers are not exported into outputs or checkpoints.

## Travel agency crawler system

Travel agency crawlers live in the `travel_crawlers` package. Tahagasht and
the restricted Dalahoo provider are registered. Hipersia is retired and retained only for historical archive review.
List active agencies and available commands:

```bash
.venv/bin/travel-crawl list
.venv/bin/travel-crawl tahagasht --help
.venv/bin/travel-crawl tahagasht tours --help
```

### Directory layout

```text
travel_crawlers/
  cli.py, __main__.py       # Shared CLI: agency selection and command forwarding
  models.py                # AgencySpec and CommandSpec registration contract
  registry.py              # Registered agency adapters
  core/
    browser.py             # CDP configuration and loopback endpoint validation
    pacing.py              # Global pacing across workers
    robots.py, sitemap.py  # Public robots rules and sitemap parsing
    serialization.py       # Sanitization, JSON and compressed evidence files
    paths.py               # Separate archive directory for each agency
  agencies/
    hipersia/              # Retained historical source parser and archive code; not registered
    tahagasht/
      adapter.py           # Agency identity and supported commands
      config.py, scope.py  # Site origin, data paths and URL scope rules
      extract.py           # Page DOM extraction JavaScript
      store.py             # SQLite schema, writer lock and crawl frontier
      crawl.py, tours.py   # Public inventory and full category expansion
      audit.py             # Rendered templates, HAR capture and evidence import
      discover.py          # Magazine discovery and public filtering audit
      wordpress.py         # Full public magazine records and media metadata
      entities.py          # Normalize saved tour, article and contact data
      search_audit.py      # Explicit dated flight/hotel search examples
      search_entities.py   # Normalize captured flight/hotel API records
      verify.py, report.py # Archive validation, HTML report and exports
var/
  tahagasht/               # Existing database, captured evidence and exports
  hipersia/                # Historical evidence and checkpoints, if present
```

### Dalahoo fixed departures

Dalahoo uses bounded anonymous HTTP collection and a separate resumable archive.
After discovery, `python -m travel_crawlers dalahoo qualify` examines due candidates,
records dated decisions and persists validated offers. Use `.venv/bin/python` and
repeat bounded runs until status reports complete cohort qualification. See the
[candidate examination report](docs/DALAHOO_CANDIDATE_QUALIFICATION.md).
Current publication is restricted to individually qualified source programs; foreign
base fares retain partial pricing and additional airfare, while unreviewed routes
stay pending and noncurrent. See [scope, commands and
qualification evidence](docs/DALAHOO_CRAWLER.md). The Telegram browser still exposes
only Tahagasht; this provider registration does not deploy a new Mini App agency.

### Archived Hipersia

Hipersia is absent from the active registry, shared crawler commands and catalog
imports. Its historical implementation, tests and private evidence are preserved
for review; read-only archive status and integrity checks remain available through
its retained module. See [archive scope and retirement](docs/HIPERSIA_CRAWLER.md).
Reactivation requires a new OpenSpec change and fresh source/availability audit.

### Run Tahagasht

Keep your existing Chrome running on `http://127.0.0.1:9339`. The crawlers attach
to that browser and close only the tabs they create.

```bash
# Read existing inventory status (no Chrome connection)
.venv/bin/travel-crawl tahagasht status
# Resume the public page inventory
.venv/bin/travel-crawl tahagasht crawl --workers 3 --delay 0.8
# Seed every sitemap tour category and exhaust native show-more controls
.venv/bin/travel-crawl tahagasht tours --workers 3
# Revisit completed categories
.venv/bin/travel-crawl tahagasht tours --refresh --workers 3
# Normalize newly archived pages, then generate exports
.venv/bin/travel-crawl tahagasht entities
.venv/bin/travel-crawl tahagasht report
```

`audit`, `discover`, `wordpress`, `search-audit`, `search-entities` and `verify`
are separate commands; use `--help` on each. `search-audit` performs the two
explicit dated search examples and is not part of a category crawl. For example,
capture rendered templates with `audit` and import those captures with
`audit --import-only` after the crawler releases the database writer lock.

The existing `tahagasht-crawl`, `tahagasht-tours`, `tahagasht-audit` and
`tahagasht-report` console commands still work. The old top-level Python source
files were moved into the package. To run a module directly, use
`python -m travel_crawlers.agencies.tahagasht.<module>`.

The source checkout continues to use **`var/tahagasht/tahagasht.sqlite3`**.
Every command accepts `--db` to select another archive; its captures and exports
use the database's parent directory. To select a data root for all agencies:

```bash
export TRAVEL_CRAWL_DATA_DIR=/absolute/path/to/travel-archives
# Tahagasht then uses travel-archives/tahagasht/tahagasht.sqlite3
```

An installed wheel defaults to `var/<agency>` under the working directory;
set `TRAVEL_CRAWL_DATA_DIR` for a fixed deployment location. Existing archives do
not need migration. Category membership, prices, hidden-card flags, completion
evidence and resume state remain in the same database.

### Add another agency

First apply the [agency source quality and current-tour gate](docs/AGENCY_SOURCE_QUALITY.md).
An attractive listing or descriptive itinerary is insufficient if current dates,
source-owned route/price facts or a working booking path cannot be evidenced.
Evaluate prose, section lists and daily programs as well as tables and APIs.

Use the project Codex skill family: [$agc](.codex/skills/agc/SKILL.md) provides shared rules and existing-provider workflows; [$agc-init](.codex/skills/agc-init/SKILL.md) develops a new agency crawler. Both maintained copies are tracked with the repository.

The [permanent owner rules](AGENTS.md#mandatory-agency-crawler-architecture-and-investigation)
apply to every agency addition and debugging change. Begin with OpenSpec planning.
Use Playwright attached to the existing known-profile operator Chrome through the
configured loopback CDP port (default `http://127.0.0.1:9339`) to directly observe
the relevant DOM/rendered states, pagination, traffic and website-used internal
APIs. Preserve the profile, operator tabs and shared lane. Record sanitized dated
evidence and limitations; unavailable/busy sessions leave required observation
pending rather than justify a substitute browser profile or a completion claim.

Use that evidence to prefer efficient direct HTTP/API requests and parsing for
recurring collection. Selenium and full-page/headful automation are not the
default collection strategy. Document any necessary attached-browser operation
with its observed reason and smallest feasible scope. CPU and memory management
are critical: reuse connections, bound concurrency/queues/tabs/payloads, preserve
pacing and request/pagination/time/retry budgets, stream or batch observations,
persist incrementally and resume from checkpoints. Record the representative
workload, request count, concurrency, elapsed time, available peak-memory/CPU
observations and measurement limitations. Existing Google/Neshan browser
transport requirements remain unchanged. See the [workflow guide](docs/OPENSPEC_WORKFLOW.md#permanent-agency-crawler-rules).

1. Create `travel_crawlers/agencies/<agency_slug>/` with `__init__.py` and its
   site implementation. Keep its origin, URL scope, selectors, API interpretation,
   schema and extraction rules inside that package.
2. Reuse `core` for CDP validation, pacing, sitemap/robots handling, sanitization
   and `agency_data_dir("<agency_slug>")`. Give the agency its own database.
3. Every new agency must inherit `BaseTravelCrawler` from `travel_crawlers/base.py`: `agency`,
   `capabilities`, `discover_tours`, `collect_tour` and `normalize_tour` are
   required. Return validated `NormalizedTourBundle` objects from
   `travel_crawlers/domain.py`. Override `refresh` for supported live collection and
   `quote` only when exact package quoting is implemented. The shared base owns
   crawl events, validation, normalization checkpoints and retry/resume behavior.
   Expose each supported console command as a synchronous `main(argv=None)` that parses
   the provided argument list. Async implementations can call `asyncio.run` from
   this entry point. Help and imports must not start browser or database work.
4. Define `AGENCY = AgencySpec(...)` in the agency's `adapter.py`. Map only its
   supported commands to `CommandSpec(description, "package.module:main")`.
   Set `crawler_factory="package.provider:YourAgencyCrawler"` and register that
   adapter in `travel_crawlers/registry.py`. `create_crawler` verifies inheritance
   and agency identity before returning an instance.
5. Add fixture tests for that site's scope, fields, pagination/expansion and
   persistence. Verify shared ABC/registry compliance, compare the output with
   scoped CDP observations and record resource-use evidence/limitations. Run the
   shared dispatch tests and install with `pip install -e .`.
   Package discovery automatically includes the new agency directory.

The shared CLI then exposes `travel-crawl <agency_slug> <command>`. Agency
schemas and collection rules can differ; registration does not assume other
sites share Tahagasht's DOM, WordPress APIs or show-more behavior.

### Shared normalized tour catalog and agent interface

The common contract distinguishes a **tour product**, a **variant**, a
**departure**, **accommodation/transport options**, an advertised **offer**, and
an exact **quote**. Prices reference their hotel choice, departure applicability,
traveler/age rules and occupancy. Independent hotel and flight responses are not
combined into package offers. Unmapped source fields and original observations
remain available for later extraction.

The schema covers route/location, original and converted dates, duration,
hotels/stars/meals/rooms, transport segments, included and optional services,
adult/child/infant price components, discounts, payments, cancellation and visa
conditions. Optional values stay unknown when the source does not supply them.
Hotel cities derived from alternatives explicitly have unknown route order.

```bash
# Import the existing archive without contacting the website; repeated imports resume
.venv/bin/travel-catalog import tahagasht
# Equivalent agency command
.venv/bin/travel-crawl tahagasht normalize
# Refresh sitemap tour categories through Chrome, then normalize their archive
.venv/bin/travel-catalog import tahagasht --refresh --max-seeds 100
# Find offers whose hotel, meal plan and duration match together
.venv/bin/travel-catalog search 'دبی' --nights 4 --hotel-stars-min 5 --meal-plan BB
# Read a complete tour bundle and its options/evidence
.venv/bin/travel-catalog get TOUR_ID
.venv/bin/travel-catalog offers TOUR_ID
.venv/bin/travel-catalog evidence ENTITY_ID --field amount_decimal
.venv/bin/travel-catalog source SOURCE_ID
# Compare exact traveler requirements; totals remain separate by currency
.venv/bin/travel-catalog compare OFFER_ID --party party.json
# Export the interoperable schema and the entire catalog
.venv/bin/travel-catalog schema --output var/travel-catalog/contract-schema.json
.venv/bin/travel-catalog export --output var/travel-catalog/tours.jsonl.gz
.venv/bin/travel-catalog verify --output var/travel-catalog/verification.json
.venv/bin/travel-catalog report --output var/travel-catalog/quality-report.json
```

Every catalog command accepts `--catalog /absolute/path/catalog.sqlite3`.
The default is `var/travel-catalog/catalog.sqlite3`, separate from agency
archives; `TRAVEL_CRAWL_DATA_DIR` also controls its parent root. Imports retain
immutable bundle versions, source checksums and field evidence. Progress is
JSON events on stderr; the import's final result is JSON on stdout.

An example `party.json`:

```json
{
  "travelers": [
    {"id": "adult-1", "category": "adult"},
    {"id": "adult-2", "category": "adult"},
    {"id": "child-1", "category": "child", "age": 5, "bed_requirement": "with_bed"}
  ],
  "room_occupancy": 2
}
```

`room_occupancy` identifies the advertised sharing rate. It does not assert
that the hotel permits the entire party in that room. Missing child age/bed
rules, unknown currencies and unresolved multi-room allocation require a
quote. `published_components_total` is a source-based calculation and may be
partial. `complete_total` is populated only for an exact offer with explicitly
complete mandatory-cost coverage and no confirmation requirement. The service
does not guess exchange rates, choose the cheapest incompatible rate or apply
unverified discounts. Use `--include-expired` to inspect historical departures.

Tahagasht's current mapper imports both static package details and published
date-search configurations. It preserves every category-card price occurrence,
including exclusions and conflicting prices, with separate source references.
Published hotel rates are treated as indicative. Live **package** quotes are
currently `unsupported`; this is exposed through capabilities and quote
responses. Separately captured flight/hotel searches remain in the agency archive.

Python consumers use the same methods across agencies:

```python
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.domain import TourFilters
from travel_crawlers.service import TourQueryService

with TourCatalog(readonly=True) as catalog:
    service = TourQueryService(catalog)
    results = service.search_tours(TourFilters(destination="Dubai", nights=4))
    tour = service.get_tour(results["results"][0]["tour_id"]) if results["results"] else None
```

For an HTTP consumer:

```bash
.venv/bin/travel-catalog serve --host 127.0.0.1 --port 8805
```

Endpoints: `GET /v1/health`, `/v1/stats`, `/v1/schema`, `/v1/tools`,
`/v1/tours/{id}`, `/v1/tours/{id}/offers`, `/v1/sources/{id}`,
`/v1/evidence/{id}?field=amount_decimal`; `POST /v1/search`, `/v1/compare`,
and `/v1/quote`. `/v1/tools` supplies machine-readable request schemas. The
quote request includes agency/tour identity, dates, exact traveler ages and
selected choices; its original request and fingerprint are retained.

Models use [Pydantic validation and JSON Schema](https://docs.pydantic.dev/latest/concepts/json_schema/).
Explicit Jalali dates use [jdatetime conversion](https://pypi.org/project/jdatetime/);
yearless expressions such as «ویژه دی» remain yearless.

## Run and resume

Keep the Chrome session you started running. The installed environment is ready:

```bash
.venv/bin/neshan-search 'داروخانه' --max-requests 1000 > locations.json
```

This resumes your existing query checkpoint, adds category discovery when the
query exactly matches an observed category label, and performs up to **50 place
detail requests** after discovery. Progress and diagnostics go to stderr; stdout
is JSON. Your previous checkpoint is backed up to `.sqlite3.v1-backup` before its
first schema migration. Completed reads and existing locations are retained.
Use `--fresh` only when you want to replace this query's state.

For photos, reviews, city/category breadcrumbs, branches, similar places, and
related categories as well as details:

```bash
.venv/bin/neshan-search 'داروخانه' --max-requests 1000 \
  --enrichment full --enrich-requests 200 --max-pages 2 > locations.json
```

Enrich already discovered places without scheduling more discovery reads:

```bash
.venv/bin/neshan-search 'داروخانه' --max-requests 0 --category off \
  --enrichment full --enrich-requests 200 > enriched-locations.json
```

Repeat to continue pending enrichment. The default cache lifetime is 24 hours
**within a query checkpoint**. Increasing `--max-pages` continues previously
truncated photo/review collections. Cached results from earlier runs remain in
the output. You can export the checkpoint without touching Chrome:

```bash
.venv/bin/neshan-search 'داروخانه' --max-requests 0 --enrich-requests 0 > snapshot.json
```

For a smaller area:

```bash
.venv/bin/neshan-search 'بانک' --scope bounds \
  --bbox 51.39 35.74 51.41 35.76 --max-depth 3
```

`--scope map` uses the UI search's observed initial bounds. All pages created by
the crawler are closed afterward. Your separately running Chrome and existing
tabs remain available.

## Budgets and rate limits

| Option | Default | Meaning |
|---|---|---|
| `--max-requests` | `100` | Successful discovery reads per invocation, including category lists |
| `--enrich-requests` | `50` | Separate enrichment work budget; `0` disables additional enrichment reads |
| `--enrichment` | `details` | `none`, `details`, or `full` |
| `--category` | `auto` | Exact observed category label inference; explicit slug or `off` also supported |
| `--delay` | `3` | Minimum seconds between controlled browser API request starts |
| `--max-retries` | `2` | Retries per transient failure |
| `--retry-wait` | `90` | Total cooldown waiting budget per invocation, in seconds |
| `--cache-ttl` | `86400` | Enrichment cache lifetime, in seconds |
| `--max-pages` | `2` | Maximum pages per photo/review resource; ten records requested per page |
| `--min-depth` | `4` for Iran | Baseline grid depth; maximum `7` |
| `--max-depth` | `8` | Refinement limit; maximum `12` |

Discovery budgets exclude retries and the UI seed request. Inspect
`transport.attempts_this_run` for controlled request attempts including those.
The website can independently request assets and perform normal UI telemetry.
An enrichment budget counts completed jobs, including skipped HTTP 404/410 jobs.
The three-second pacing is a starting policy, not a guarantee against rate limits.

HTTP 429 and transient server/network failures trigger bounded backoff. A
`Retry-After` header is respected; a 429 also imposes at least a 60-second cooldown
and increases subsequent pacing. When the wait budget is insufficient, the crawl
stops with partial results and `error_info.retry_at`. Cooldown and pacing survive
restarts and apply across queries. A single process lock prevents concurrent
crawls against the same loopback CDP port, including `localhost`/`127.0.0.1` aliases.
State for this browser lane lives under `~/.local/state/neshan-cdp/`.

The CLI exits **2 for a partial failure**, prints its error and retry time to
stderr, and still outputs the accumulated JSON. Validation/setup errors without
an available result exit 1. A normal budget stop exits 0. Failed work stays
pending. Deleted/unavailable enrichment resources (404/410) are reported as
failed jobs without blocking other places.

## Output and data quality

Each location preserves `id`, `crowd_id`, `title`, `address`, `category`, `type`,
`type_title`, coordinates, rating, rating vote text, phone, website, and map URL.
Additional search fields include `image_urls`, `status_text`, `is_ad`,
`publish_status`, numeric `rating_vote_count`, and `quality_flags`.

Detail enrichment can add:

- `detail_title`, `detail_type_title`, `full_address`;
- `phones`, `websites`, `today_hours`, `weekly_hours`;
- `details_observed_at`, `verification_icon_url`.

Full enrichment can also add `city_slug`, `category_slug`, `breadcrumbs`,
`photos`, `reviews`, `branches`, `similar_places`, and `related_categories`.
Empty or unavailable fields remain empty/null; not every place publishes them.
The verification icon is source metadata, not an independently verified claim.

`resource_status` records each resource's capture time, last page, potential
additional pages, and truncation. Reviews have no observed authoritative total;
full enrichment does not promise every review. Open/closed status and today's
hours are **snapshots at their capture time**, not live status at export time.
Persian weekday and hour text is preserved while HTML markup is removed.

Repeated sightings merge useful fields instead of discarding duplicates. Cached
details take precedence over search cards for contact/rating/status fields.
Missing newer contacts do not erase previously published contacts. New detail
responses can clear stale hour/status fields. Photo/review updates use stable
identities to avoid duplicated records. `sources`, `provenance`,
`field_sources`, `field_observed_at`, and first/last observation times record the
origin and freshness of values. Older checkpoint rows are labelled `legacy_search`
where the original tile provenance was not recorded.

`quality` provides availability counts and the number of flagged locations.
Pharmacy titles containing the observed conflicting terms for wheel balancing,
wastewater treatment, or a tailings dam are flagged for review and retained.
This is a narrow heuristic, not independent business verification: Neshan's own
place details can repeat an incorrect category.

## Geographic coverage

The generic search's nominal result cap/refinement threshold is **30**. Responses
at or above that threshold are subdivided. No generic search cursor or total was
observed, and `search-in-bound=true` can return points outside its rectangle.
Category lists returned **50** places in the tested pharmacy requests, also
without an observed pagination contract.

The crawler schedules baseline leaf cells directly, even for sparse queries.
At depth four these are a 16 × 16 bounding grid. Major-city cells are searched
first, followed by cells in an order dispersed across the geography. Capped cells
are refined after the baseline cells. Category requests alternate with generic
searches, using major-city centers and baseline-cell centers. Exact category
queries can supplement generic discovery; named businesses and arbitrary text
queries are not automatically widened to all businesses in their category.
Category mode/configuration can be changed to `off`; changing an already resolved
category to a different slug requires a fresh checkpoint.

Locations are deduplicated by place identity and filtered against the requested
root bounds and bundled Natural Earth 1:50m Iran geometry. The country mask's
coastline and borders are approximate. Results outside a particular tile but
inside the root search area are retained; the service's tile bounds are not strict.

Inspect:

- `coverage.requests`: cumulative successful **generic tile** reads, retained for compatibility;
- `coverage.requests_this_run`: this run's successful generic + category discovery reads;
- `capped_tile_count`: all observed capped tiles, including parents already refined;
- `terminal_capped_tile_count`: capped cells at the depth limit; increase `max_depth` to reopen them;
- `saturated_tile_count`: compatibility alias for `terminal_capped_tile_count`;
- `unsearched_tile_count`, `pending_baseline_tile_count`, `pending_category_requests`;
- `tile_bounds_diagnostics`: measured returned/inside-tile counts and new locations;
- `coverage.scan_finished`: all enabled discovery work was processed;
- `enrichment.finished`: all eligible enrichment jobs were processed for these page/cache settings;
- `status`: `scan_finished`, `budget_exhausted`, or `partial_error`;
- `exhaustive`: always **false**. Finishing scheduled work cannot establish that every matching location in Iran was discovered.

## HTTP API

```bash
.venv/bin/neshan-search-api --port 8790
```

```bash
curl --fail-with-body --json \
  '{"query":"داروخانه","max_requests":1000,"enrichment":"full","enrich_requests":100}' \
  http://127.0.0.1:8790/search
```

`GET /healthz` checks CDP reachability. `POST /search` accepts `query`, `scope`,
`bbox` (`[west,south,east,north]`), `max_requests`, `min_depth`, `max_depth`, `fresh`,
`category`, `enrichment`, `enrich_requests`, `max_pages`, `cache_ttl`,
`max_retries`, and `retry_wait`. Their defaults match the CLI. HTTP discovery and
enrichment budgets each have a maximum of 2,000; filesystem paths are not accepted.
`category: null` or `"off"` disables category discovery.

Invalid input returns 400 without touching Chrome. Partial rate-limit responses
return **429 with Retry-After and the accumulated result JSON**; other partial
upstream failures return 502 with that JSON. Normal budget stops return 200.
The service binds only to loopback and serializes work across its requests;
the shared browser lane additionally coordinates separate processes.

## Python, installation, and verification

```python
import asyncio
from pathlib import Path
from neshan_search import search_browser

result = asyncio.run(search_browser(
    'داروخانه', max_requests=100, enrichment='full', enrich_requests=50,
    state_dir=Path('var/crawls'),
))
print(result['count'], result['error'], result['coverage'])
```

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m unittest discover -s tests -v
```

No Playwright browser download is needed. The [protocol audit](docs/PROTOCOL_AUDIT.md)
records the observed frontend contracts and live acceptance. An optional bounded,
redacted HAR can be regenerated with:

```bash
.venv/bin/python scripts/audit_browser.py 'داروخانه' --details
```

It saves under ignored `var/audit/`; cookie/auth headers are omitted and known
sensitive fields are redacted. Checkpoints and browser rate-state files use 0600
permissions. Private endpoint/codec drift produces an explicit error with work
retained for inspection and resume.

Sources: [Neshan public Search API](https://platform.neshan.org/docs/api/search-category/search/)
and [Natural Earth country geometry](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_50m_admin_0_countries.geojson).

## Search one province (English or Persian)

All 31 provinces are supported. These two commands select the same province and
resume the same checkpoint:

```bash
.venv/bin/neshan-search 'داروخانه' --province Tehran --max-requests 100 > tehran.json
.venv/bin/neshan-search 'داروخانه' --province 'تهران' --max-requests 100 > tehran.json
```

`Tehran Province`, `استان تهران`, case variants, and common observed name variants
are also accepted. This selects **Tehran province**, including its other towns
and rural areas. The selected polygon controls tile selection, category centers,
and coordinate filtering; a bounding rectangle alone does not exclude nearby
Alborz locations. Province discovery has a default baseline depth of **3**.
Optional `bbox` further narrows the province; non-overlapping boxes are rejected.
Keep the default `iran` scope with `province`; `map`/`bounds` scope combinations
are rejected. Without a province the existing nationwide behavior is preserved.

```bash
.venv/bin/neshan-search --list-provinces
```

HTTP requests accept the same names:

```bash
curl --fail-with-body --json \
  '{"query":"داروخانه","province":"تهران","max_requests":100,"enrichment":"full","enrich_requests":50}' \
  http://127.0.0.1:8790/search
```

`GET /provinces` lists the canonical English/Persian names and slugs without
using Chrome. Unknown names return HTTP 400 before browser access. Output has
`scope: "province"` and a `province` object with canonical names and a boundary
hash. Province checkpoints are separate from nationwide checkpoints, and the
boundary identity is validated on resume. `outside_region_tiles_skipped` reports
tiles excluded by the selected mask; the older Iran-only counter is null for
province searches.

Boundaries are bundled [Natural Earth 1:10m administrative polygons](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-1-states-provinces/),
extracted from the [upstream GeoJSON](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_10m_admin_1_states_provinces.geojson).
They are approximate, not surveyed administrative boundaries. No online
geocoding or boundary service is needed at runtime; ranked-search coverage remains
non-exhaustive.
# Telegram Mini App

The **تورهای طاهاگشت** tab browses the saved tour catalog with route, date,
duration, hotel, meal, transport and published-price filters, sorting and full
structured details. Only tours with fresh, positive evidence from current category listings are
shown. Archive, hidden and expired tours cannot be enabled in the Mini App. Browsing tours does not spend the Google Maps demo quota.
See [tour browser and deployment details](docs/TELEGRAM_MINIAPP.md#tahagasht-tours).
Supported online packages expose date-selected flight and room quotations.
Recurring Tahagasht collection uses bounded pooled HTTP and offline parsing;
[supported scope and measured efficiency](docs/TAHAGASHT_LIVE_QUOTES_AND_EFFICIENCY.md)
include the remaining static/group and inventory limitations.

A Persian Telegram Mini App is available for **Tehran, Dubai and Istanbul**,
with a free-text query, a lifetime maximum of five accepted searches per Telegram user
(including historical saved searches), one accepted search every 10 minutes, live
WebSocket progress/cards, structured results, existing Google Maps rankings and
in-app results. **توقف جست‌وجو** preserves collected results and lets users submit
another term immediately after cleanup when a lifetime turn remains. Searches
finish after five minutes without a newly found location, with a 15-minute total
execution limit. **نتایج آماده** offers the saved Tehran travel-agency list beside
the query input; browsing/filtering/ranking it spends no quota. Stopped accepted
searches still count toward the five-turn limit. JSON download is disabled in this demo. Other cities are explicitly under construction.
It runs through the attached Chrome on this machine and can be exposed through
the configured HTTPS tunnel (temporary Cloudflare Quick Tunnel or Tailscale
Funnel). See [deployment and limits](docs/TELEGRAM_MINIAPP.md).

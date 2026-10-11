# Google Maps through attached Chrome

For country, state/province and worldwide searches, see
[global coverage](GLOBAL_GEOGRAPHY.md). Use `--country US --state California`,
`--country Canada --province Ontario`, or `--country all`.

The Google connector uses Playwright to attach to the operator Chrome on port
9339. It searches in an owned page, observes structured web responses, scrolls
the result list, and opens public place details. The browser retains cookies and
identity. The connector closes its page and disconnects when finished.

## Search a province

```bash
.venv/bin/google-maps-search 'داروخانه' \
  --province Tehran \
  --max-requests 100 \
  --enrichment full --enrich-requests 500 \
  --photo-pages 50 --review-pages 50 \
  --output google-locations.json
```

`--province تهران` resolves to the same province and checkpoint. All 31 provinces
support English and Persian names. `--list-provinces` prints names without Chrome.
Province polygons are approximate Natural Earth boundaries; Tehran province
includes places outside Tehran city and excludes Karaj in Alborz.

Omit `--province` to cover Iran. A baseline grid is planned before requests, then
dense or truncated tiles are refined. Request order favors major urban areas.
`--discovery-order yield` (default) prioritizes children of tiles that produced
more new local places per action, within the same depth. It preserves all planned
tiles. `--discovery-order breadth` retains the original geographic ordering.
`--min-depth` defaults to 3 for a province, 4 for Iran, and 0 for explicit bounds.
These are quadtree depths: depth 4 plans 16 × 16 rectangles, then excludes cells
outside the selected polygon. They are not a promise of complete coverage.

For a small area:

```bash
.venv/bin/google-maps-search 'قهوه خانه' --scope bounds \
  --bbox 51.37 35.67 51.42 35.72 --min-depth 0 --max-depth 3 \
  --max-requests 30 --enrichment full --enrich-requests 10 \
  --output google-coffee.json
```

An optional bbox can also narrow a selected province; the polygon still filters
the output. Coordinates are ordered west, south, east, north.

## Budgets and coverage

Google handles search parameters and continuation tokens in its own UI.
**`--max-requests` counts controlled discovery UI actions:** opening a search or
scrolling its results. It does not count every HTTP request. One action can cause
several Google requests; scripts, images and map tiles are excluded from this
budget. `transport.observed_data_responses_this_run` counts recognized search and
place and recognized gallery response events separately. It does not count all
review RPC traffic or asset requests.

`--max-pages` defaults to 3 observed search batches per tile. A batch contained
20 records in the audit; this is an observation, not a guaranteed cap. Scrolling
may expose preloaded cards before triggering another batch. `--max-scrolls`
defaults to 30 and bounds the work even when no batch arrives. UI prefetching can
overshoot the batch limit; the UI action budget remains strict.

Progress goes to stderr. JSON goes to stdout unless `--output` is used.
`--output` atomically replaces the file with a complete, synced JSON export in
mode 600. A failure before replacement preserves the previous export. Shell
redirection uses your shell's umask and does not provide this atomic replacement.

Coverage reports local versus out-of-tile results, discarded out-of-area places,
pending tiles, terminal limited tiles and stop reasons. Refinement uses local
results and never splits a tile with zero local matches. Google may rank or move
results beyond the requested viewport. Local coordinate checks enforce the
selected output area, subject to boundary approximation.

`coverage.exhaustive` is always false. A displayed list end does not establish
that every matching location has been found. `bounded_scan_finished` means the
configured work queue finished. Check terminal limited tiles and enrichment
counts to understand remaining limitations.
`bounded_scan_with_gaps` means the work queue finished but terminal tiles or
collections remain limited. `budget_exhausted` means a work queue still has
pending items. Normal exit code 0 is not a completeness claim.

Progress names both units: `pending_tiles` and `pending_enrichment_jobs`.
Discovery also reports `new_places` and `new_local_places`. Long resource jobs
report their collected count periodically. The final stderr line includes the
status and limited collection count. Completing one detail job in full mode
schedules four resources, so the enrichment queue can grow by a net three.
`coverage.yield_by_depth` and `last_attempts` report action cost and new/local
yield for attempts made with version 0.6.1 onward. Historical checkpoints have
no invented per-action history. `coverage.capture_counts` distinguishes records
first accepted from observed responses, initialization state and DOM links;
these are sightings across searches, not globally unique places.

## Resume and enrichment

Repeat the command to continue its checkpoint. Google checkpoints live under
`var/google-crawls`, separately from Neshan. Query, region, baseline depth,
language and discovery paging policy identify a checkpoint. Increasing
`--max-depth` revisits terminal limited tiles. Changing the language or paging
policy creates a different checkpoint. Explicit incompatible checkpoint paths
are rejected. `--fresh` replaces only the selected Google checkpoint.

An unfinished search stopped by the action budget remains pending. Resuming
reopens that tile from the beginning and deduplicates its records. Use enough
actions to finish a tile, or `--max-pages 1` for a deliberately shallow scan.

Full enrichment is the default. `--enrichment details` retrieves the available
structured place facts in one navigation; `--enrichment none` only discovers
places. Full mode additionally opens About, Menu, the photo gallery and Reviews
where present. These are separate durable jobs. A currently validated place view
is preferred; otherwise detail jobs are prioritized, then resource jobs are
grouped by place: About, Menu, Reviews, then Photos. Tabs reuse the owned page
only while its public URL identity matches the requested place. A small budget can leave
several resources pending. One job is attempted after each discovery tile;
the remaining enrichment budget then drains the queue.

`--photo-pages` and `--review-pages` default to 20 visible snapshots per place
and can be raised to 1,000. These are UI snapshots, not API pages. Gallery
scrolling observes all records in a validated gallery response before advancing
to the next batch. If that private response contract changes, it falls back to
overlapping viewports. Review comments are expanded with their visible More buttons
and original-language text is collected with See original when available.
Each navigation, tab click, scroll, translation toggle and comment expansion consumes
one enrichment action. Photos are public URLs/metadata; files are not downloaded.

`--max-photos` and `--max-reviews` default to **0**, meaning no item-count target.
Page limits and the separate action budget still apply. Positive values stop
additional collection after that target is reached. Metadata/photos already
supplied by a detail response or stored by a previous run are retained, even
when they exceed a newly lowered target. There is no 20-photo or 200-review
storage truncation.

Every collection snapshot is committed before the next browser action. A budget
cutoff leaves that resource pending. Resume restores its saved scroll position
through the public UI and deduplicates records already collected. Google can
clamp a restored position until more cards load, requiring some replay actions.
Raising page/item limits reopens those resource jobs in the same checkpoint.
Completed About/Menu and current detail jobs remain cached. Version 0.5 upgrades
existing Google checkpoints to the expanded parser without deleting locations.

The collector waits briefly and performs at most three initial panel scrolls
when review/photo cards have not rendered yet. These scrolls use the normal
action budget and pacing. A cutoff remains pending, preserving saved records.
This handles review cards loaded only after scrolling past the topic/histogram
panel. Empty rendering remains a limited observation, not proof of no content.

Version 0.6.1 automatically reopens `no_rendered_items` and
`scroll_target_missing` jobs, at most twice per readiness revision and at least
five minutes apart. It retries a job at most once in a run; completed reviews
are retained. An explicit retry is available for other limited collections:

```bash
.venv/bin/google-maps-search 'بردگیم' --province Isfahan \
  --max-requests 0 --enrich-requests 500 --enrichment full \
  --photo-pages 100 --review-pages 100 --retry-limited \
  --output google-retried.json
```

Keep the original discovery paging, language and region settings to reuse the
checkpoint. `--retry-limited` reopens limited resource jobs once without clearing
locations or complete jobs. It can still reach a page limit or stall on the UI;
larger budgets do not imply complete source coverage.

Each place's `collections` reports per-resource status, stop reason, count,
snapshot count, observation time, and whether completeness was established.
Missing tabs are **unavailable**, not empty datasets. Stalled lists and page/item
caps are **limited**. Review completeness is only marked when collected IDs reach
the displayed aggregate count and collected comments are expanded; that count
may include ratings without comments. `id_coverage_complete`, `text_complete`
and original/translated-text counts distinguish these different measures.
An absent or limited photo list is never declared exhaustive. The rendered About
and Menu panels are retained as `about_text` / `menu_text` for public values that
have no stable structured representation. Review relative dates remain relative;
they are not converted into invented publication timestamps.

`enrichment.resources` summarizes pending/done/failed jobs. `completed_places`
counts completed detail jobs; `full_attempted_places` counts places with an
attempt recorded for every full-mode resource. `limited_collections` identifies
collections whose contents remain incomplete. `full_incomplete_places` means
resources remain unattempted or budget-interrupted. Completing a bounded attempt
does not establish that all Google content was retrieved.
`attempts_finished` reports whether requested jobs finished without pending or
failed work. `content_complete` remains false because there is no authoritative
total for every resource. `collection_statuses` summarizes outcomes by resource
and stop reason. `retryable_collections` counts initial-rendering/scroll-target
gaps. `job_metrics` reports action cost, attempts and wall time by resource kind
for new attempts. `transport.reused_detail_views_this_run` counts avoided detail
navigations; `warning_counts` attributes new sanitized warnings to their phase.
`text_complete` refers only to collected reviews, as stated by
`text_completeness_scope`; an empty list with a positive expected count is false.

Enrich existing results without discovery:

```bash
.venv/bin/google-maps-search 'داروخانه' --province تهران \
  --max-requests 0 --enrichment full --enrich-requests 30 \
  --output google-enriched.json
```

Keep discovery options the same as the original run. Export without Chrome:

```bash
.venv/bin/google-maps-search 'داروخانه' --province Tehran \
  --max-requests 0 --enrich-requests 0 --output google-snapshot.json
```

Detail visits have a default 24-hour checkpoint TTL. IDs deduplicate by the
observed Google feature ID; the public place ID and numeric CID are also retained.
Fields have source and observation-time metadata. Times are Unix seconds and
refer to this crawler's observation, not Google's last edit date.
Explicit opening-hour display labels repair missing clocks such as sparse
midnight values. `clock_fallback: display_label` identifies this derivation.
`state` distinguishes scheduled, closed, open_24_hours and unknown intervals;
`closes_day_offset` identifies overnight closing. Ambiguous/invalid labels are
not guessed. Cached exports receive this normalization without changing their
original source observation timestamps or requiring a new detail navigation.

## Query relevance

Each place has `query_relevance`: direct evidence, mixed evidence, or only a
source search match. The diagnostic score is not a probability or verification.
It lists matching terms and source fields. For boardgame queries it recognizes
English/Persian variants and flags game-net/billiards/video-gaming titles as
potential mixed-use venues. Every result remains an unverified candidate and
no place is silently deleted. `relevance` summarizes these statuses.

## Ranking (version 0.7)

The default export order is now **reputation**. `--ranking title` keeps
alphabetical ordering. Scores belong to this product and use public Maps data;
they are not Google's private search-ranking or Google Analytics scores.

| Mode | Ordering within a relevance group |
| --- | --- |
| `reputation` | Adjusted Google star rating, using the displayed rating count |
| `visibility` | Displayed rating count; this measures review visibility, not visits or sales |
| `nearby` | Weighted adjusted rating and proximity to a supplied origin |
| `title` | Alphabetical title, then stable place ID |

Rated candidates come first, followed by unscored candidates. Places without
a valid 1–5 rating and a positive rating count have a **null score** and a separate
`unrated` group. Nearby candidates with missing coordinates have a separate
`missing_coordinates` group. Nothing is silently filtered. Title mode retains
one alphabetical list instead of separating rated/unrated places.
Visibility mode can score a known positive rating count even when the average
rating is unavailable; `rating_available` remains false and adjusted quality
stays null. It needs the count, not an invented star average.

By default, each scored group orders `direct_evidence`, `mixed_evidence`, then
`source_search_match_only` **before** ordering scores. This makes potential
game-net/mixed-use matches reviewable rather than giving their rating precedence
over a direct candidate. The evidence itself remains unverified; a matching
Google category alone is not business verification. `--no-relevance-first`
sorts by score across these relevance groups.

### Adjusted rating

```text
adjusted_rating = (n * R + m * C) / (n + m)
```

`R` is the Google rating, `n` is its displayed rating count, and `m` defaults to
20 (`--rating-smoothing`). `C` defaults to the rating-count-weighted mean of all
rated candidates in this export. `--rating-prior 4.2`, for example, uses a fixed
prior instead. Small samples move toward the prior; the formula does not
guarantee that a larger sample always outranks a smaller one. An automatic prior
can change as more places are discovered and is not a universal population mean.
Use a fixed prior if you need consistent scoring across repeated exports.

`rating_weight = n / (n + m)` identifies the contribution of the observed rating.
It is not a statistical confidence interval. `evidence_volume` describes rating
count only: low below 20, moderate from 20–99, high from 100. These labels do not
verify review authenticity. We do not add score bonuses for captured photos,
available contact fields, Local Guide labels or Popular Times. The last is
relative to each business's own peak, not comparable visitor volume.

### Nearby ranking

```bash
.venv/bin/google-maps-search 'بردگیم' --province Isfahan \
  --ranking nearby --origin 32.6546 51.6677 \
  --max-requests 100 --enrich-requests 200 --output nearby.json
```

`--origin LAT LON` is **latitude, longitude**. It affects ranking only; use the
province/country/bbox options to control discovery scope. Distance is great-circle
distance in km, not route distance or travel time. The formula is:

```text
proximity = exp(-distance_km / distance_scale_km)
nearby_score = 100 * ((1 - w) * adjusted_rating / 5 + w * proximity)
```

`--nearby-distance-weight` supplies `w` (default 0.4, range 0–1), and
`--distance-scale-km` defaults to 5. Nearby ranking requires an origin before
browser access. Unrated nearby places keep their distance but no fabricated
quality/composite score, and remain in the unrated group.

### Rank a saved export without crawling

```bash
.venv/bin/google-maps-rank google-locations-fixed.json \
  --ranking reputation --output google-locations-ranked.json

.venv/bin/google-maps-rank google-locations-fixed.json \
  --ranking visibility --no-relevance-first --output visibility.json

.venv/bin/google-maps-rank google-locations-fixed.json \
  --ranking nearby --origin 32.6546 51.6677 --output nearby.json
```

This command uses no browser or network. Use a separate output path; the source
export is preserved. The main search CLI accepts the same ranking options.
Ranking settings do not change checkpoint identity, source observations, IDs,
collection completeness or crawl coverage. Changing them does not require
rediscovery or enrichment.

Top-level `ranking` records the mode, actual prior, full policy, formulas,
comparison counts, grouping and limitations. Each place's `ranking` records its
position, scored rank, score/scale, adjusted rating, rating weight/count,
evidence volume, distance/proximity and relevance evidence. `position` includes
all places; `rank` is null for unscored places and for title mode. Scores are
kept at full numeric precision so ties resolve deterministically by secondary
metrics, title and ID.

HTTP `POST /search` accepts `ranking`, `rating_smoothing`, `rating_prior`,
`relevance_first`, `origin`, `distance_scale_km` and `nearby_distance_weight`:

```json
{
  "query": "بردگیم",
  "province": "Isfahan",
  "max_requests": 0,
  "enrich_requests": 0,
  "ranking": "nearby",
  "origin": [32.6546, 51.6677],
  "rating_smoothing": 20,
  "relevance_first": true,
  "distance_scale_km": 5,
  "nearby_distance_weight": 0.4
}
```

HTTP requests use the service's matching default checkpoint. The CLI can select
an explicit recovered checkpoint; paths are not accepted over HTTP.

## Available fields

| Data | Output fields |
| --- | --- |
| Identity and location | `id`, `place_id`, `feature_id`, `cid`, coordinates, `map_url` |
| Names and classification | title, local title, category labels, canonical types |
| Contact | address/local address, address parts/forms, district/street/city/country components, phone(s) and dial/display variants, website/business links, plus code, timezone |
| Pricing | displayed range, range histogram, report counts/shares when supplied |
| Reputation | rating, vote count, review-topic labels and mention counts |
| Hours | dated opening hours, parsed opening/closing intervals, current hours/status labels |
| Attributes | service, accessibility, payment, amenities, parking, dining and other supplied groups; `available: false` preserves explicit negatives |
| Media | photo ID, URL and supplied variants, dimensions, display label, public attribution/Google photo date when supplied; categories, gallery image/video labels and durations |
| Menu | item names and associated photos from the place payload, rendered Menu panel |
| Reviews | ID, author/name/profile/avatar/statistics label and Local Guide indication, numeric rating, star label, expanded original and translated texts/language labels, food/service/atmosphere subratings when rendered, translation/relative-date labels, likes label, photos, owner-response text when rendered |
| Other public facts | popular-times estimates, knowledge graph ID, related-place references and rendered About panel |
| Collection diagnostics | per-resource availability, counts, limits, stop reasons, saved scroll position and timestamps |
| Provenance | sources, field sources, observation times, first/last seen |
| Query relevance | matched fields/terms, mixed-use title evidence, diagnostic score, unverified candidate status |
| Product ranking | adjusted rating, sample weighting/volume, relevance group, optional proximity, explained score and position |

Fields depend on what Google provides for that place. There is no guaranteed
email, official province code, owner verification status, or complete review list.
Related places are references only: they are never added as matches for the query.
Photos deduplicate by their stable public ID, with URL identity as a fallback.
`url_variants` preserves the different public URLs supplied by Google for one
photo; the number of URLs is not the number of distinct photos. A missing value
means that the observed response/UI did not supply it, not that the real-world
business lacks that information.
`photo_date` is the date associated with Google's photo metadata; it is not
asserted to be the camera's capture date or an independent upload timestamp.
`schema_version: 2` identifies this expanded output. Unknown internal indices,
account state, saved lists, tracking and claim tokens are not exported. Public
contributor profiles are different from the attached browser's operator identity.

## Pacing and failures

The browser lock is shared with Neshan. Google has its own persisted cooldown
state under `~/.local/state/google-maps-cdp`. Default action spacing is 3 seconds.
Rate-limit cooldowns and adaptive delays persist across runs. After 30 successful
actions, an elevated delay decreases gradually toward the configured delay.

Access/consent challenges stop the run with partial results. Resolve any challenge
in Chrome before resuming; the crawler does not solve it. Transient failures also
return partial JSON and keep unfinished work pending. Exit codes: 0 for a normal
bounded run/export, 2 for a partial error, 1 for invalid setup/configuration.
`error_info.retry_at` gives the saved cooldown timestamp when available.

## Local HTTP API

```bash
.venv/bin/google-maps-search-api --port 8791
```

```bash
curl -s http://127.0.0.1:8791/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"داروخانه","province":"تهران","max_requests":30,"enrichment":"full","enrich_requests":200,"photo_pages":30,"review_pages":30,"max_photos":0,"max_reviews":0}'
```

`POST /search`, `GET /provinces`, `GET /healthz`, and `GET /` are available.
The service binds to loopback, serializes searches and uses the same checkpoints
as the CLI. Each HTTP action budget is capped at 2,000. Partial blocked results
use HTTP 429/403; other partial errors use 502. Saved cooldowns include Retry-After.
HTTP requests also accept `retry_limited` (boolean) and `discovery_order`
(`yield` or `breadth`).

`GET /healthz` validates Chrome's CDP metadata and checks the browser lane shared
with other crawls. It returns 503 when Chrome is unavailable or its metadata is
invalid. This endpoint does not navigate Google Maps or prove Google access;
consent challenges and provider cooldowns are reported by crawl responses.

## Integrity and live health checks

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m pip check
.venv/bin/python scripts/check_google_health.py
```

The last command performs a bounded live pharmacy search in a separate
`var/health/google/checkpoints` directory, deliberately stops at its budget,
resumes enrichment, verifies the HTTP export and checks that operator tabs are
preserved. It replaces only its own health-check checkpoint and exports. It
requires Chrome on port 9339 and performs Google UI reads. See the
[health audit](GOOGLE_HEALTH_AUDIT.md) for results and remaining limitations.

## Protocol and production constraints

The observed endpoints and array indices are private web contracts. Changes can
require updating the parser; shape failures are reported and invalid records are
rejected. See [the protocol audit](GOOGLE_PROTOCOL_AUDIT.md).

Google's terms restrict bulk extraction, storage and reuse of Maps content;
the Platform also lists Iran among prohibited territories for application
distribution. Account/API eligibility and a licensed production data model need
separate evaluation. This connector's technical operation does not grant data
reuse rights. [Platform terms](https://cloud.google.com/maps-platform/terms),
[Places policies](https://developers.google.com/maps/documentation/places/web-service/policies).

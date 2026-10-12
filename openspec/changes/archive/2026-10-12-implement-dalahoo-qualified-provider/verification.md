# Dalahoo implementation acceptance — 2026-10-12

## Delivered scope

`DalahooCrawler` inherits the shared `BaseTravelCrawler`; inherited crawl/events,
bundle validation and normalization checkpoints are preserved. Lazy registry
integration supplies `crawl`, `normalize`, `status` and shared catalog import.
Recurring collection uses anonymous pooled aiohttp, not Chrome. Separate SQLite
raw archive retains grouped public captures and pending work; normalized catalog
contains validated source-owned bundles and field evidence. No dependencies added.

This is a **restricted provider**, not complete qualification of the website.
Reviewed program digests authorize only the Branjestan day excursion and Sadr Azam
onsite event. Unseen/changed route prose remains unqualified. International shared
hotel groups retain their members/rates and separate indicative airfare, without
asserting complete totals. Live quotes, seat inventory and submissions are
unsupported. Telegram's agency selector remains Tahagasht-only; no deployment,
service restart, booking, operator tab closure or push occurred.

## Evidence and source comparison

- [Manifest](../../../../tests/fixtures/dalahoo/manifest.json): 12 anonymous HTTP captures
  (three listings, nine details), source URL/time/hash and sanitized minimal actual
  HTML. Source selectors/cardinality are retained in JSON; fixtures reproduce the
  parser's semantic groups. Private inputs, headers/cookies, scripts, bank/reviews,
  tracking/external links and unrelated comparison controls are excluded.
- [Initial independent CDP comparison](../../../../tests/fixtures/dalahoo/cdp-semantics-initial.json):
  three listings and nine persisted details. Its cultural venue wording mismatch
  remains recorded, rather than presented as a passed check.
- [Venue recheck](../../../../tests/fixtures/dalahoo/cdp-venue-final.json): passed after
  separating exact venue name from explanatory arrival instructions. Browser JS
  rewrites the HTTP labels locally. Both observed label versions have regressions.
- [Final independent CDP comparison](../../../../tests/fixtures/dalahoo/cdp-semantics-final.json):
  **12 navigations, all recorded checks passed** after the venue fix and hardened
  redirect guard. Every detail has source URL, timestamp, owner selectors, public
  facts and checksum. Checks cover primary identity/title, day count, hotel group
  cardinality/names, applicable exact origin, and qualified route/fare/registration.
  Existing operator Chrome at loopback port 9339 was attached with one owned
  anonymous context/page; operator pages remained open. Only owned context closed.

An earlier bounded diagnostic exercised registration modes 1/3 and passenger
counts 1/2 on six details plus one listing, without submission. Domestic displayed
totals changed locally; reserve preview displayed `-`. No inventory API was
observed in the public read-only scope; private/booking endpoints were blocked.
This does not establish the absence of inventory operations behind those paths.
Its Python audit process used 45.7s wall, 1.598s CPU and 77,648 KiB VmHWM; shared
Chrome and Playwright driver excluded. Ignored evidence: `var/health/dalahoo-implementation-cdp/`.

Diagnostic captures allowlist every retained card/season URL, action and option
value. Unknown values are omitted. Document/XHR/fetch URLs are validated before
`route.fetch(max_redirects=0, max_retries=0)`. Redirect responses are aborted,
never fulfilled; even in-scope redirects are conservatively refused. Service
workers are blocked. Tests cover 301/302/303/307/308, no fetch for outside scope,
response disposal and size rejection. Playwright buffers this diagnostic fetch
before its retention cap; production aiohttp enforces bytes while streaming.
The decision uses the official [Route.fetch contract](https://playwright.dev/python/docs/api/class-route#route-fetch).

## Actual normalized qualification

The isolated live run saved **9 valid bundles, 0 failures, 2 current, 7 noncurrent**,
following three successfully parsed primary listings with **141 distinct candidates**.
The audit's earlier 146 candidates was a different capture, not bookable inventory.

| ID | Current | Reason / source meaning |
| --- | --- | --- |
| 33417 | Yes | Future dated bus day trip; explicit full reviewed route, exact meeting point, 3.5m toman/person and enabled same-ID registration |
| 33617 | Yes | Future onsite Tehran event; exact venue, 19:00 start, 3.4m toman/person and enabled registration; restaurant credit not added to fare |
| 33612 | No | Complete ordered route unqualified; 3.5 days retained without rounding, two hotel nights and one vehicle night distinguished |
| 33670 | No | Complete ordered walking route unqualified; origin and public fare retained |
| 33375 | No | Six hotel members share rates; partial USD package plus indicative airfare; complete route unqualified |
| 33374 | No | Four hotel members, five rates; partial foreign fare and complete route unqualified |
| 33372 | No | Fresh page lost rates/registration and is absent from refreshed foreign listing; old hotel/rate captures not borrowed |
| 31359 | No | Past departure; related execution recommendations do not replace its own date |
| 19260 | No | Visa/service, not a qualified current tour |

Published offers require agency confirmation; count controls are not available
seats. Both detail and primary listing must be fresh within 24h. Disabled, closed,
past, missing-year, conflicting dates, mixed fares and unknown ownership fail the
current classifier. Fractional days, unknown flights and incomplete hotel groups
remain explicit. Persisted SQL rate context for the six-hotel/five-rate fixture
contains 30 correctly owned member/rate rows; foreign rates do not enter default
current search. Schema integrity is `ok`, foreign-key violations 0.

## Commands and results

```bash
.venv/bin/python -m unittest tests.test_dalahoo_provider tests.test_dalahoo_source_audit tests.test_travel_crawlers tests.test_tahagasht tests.test_tahagasht_quotes -v
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/audit_dalahoo_source.py --help
.venv/bin/python -m travel_crawlers dalahoo crawl --help
```

- Focused: **55 tests, 54 passed, 1 skipped**, 2.899s.
- Required baseline: **319 tests, 318 passed, 1 skipped**, 49.338s.
- The skip is the existing opt-in Tahagasht CDP parser check. Dalahoo live CDP
  comparison was performed independently; the skip is not counted as passed.
- Help returned 0 without collection. Identity/registry/help tests reject any DB
  or HTTP startup. Cutoff/resume, fresh capture reuse, normalizer version changes,
  staged discovery failure, drift, redirected scope, streamed cap and cleanup pass.
- An initial offline import incorrectly enumerated uncaptured listing candidates;
  the captured-only discovery fix is covered by regression. Final shared import
  saved nine, failed zero and made zero upstream requests; old failed checkpoint
  history is retained separately from nine now-complete checkpoints.
- Two exploratory focused commands named nonexistent Tahagasht modules; they
  failed at test loading and were replaced by the explicit passing command above.

Final browser command (returned 0):

```bash
.venv/bin/python scripts/verify_dalahoo_provider.py \
  --catalog var/health/dalahoo-qualified/catalog.sqlite3 \
  --output var/health/dalahoo-semantics-final.json \
  --id 33417 --id 33617 --id 33612 --id 33670 --id 33375 \
  --id 33374 --id 33372 --id 31359 --id 19260
```

Live force-refresh command (returned 0):

```bash
.venv/bin/python -m travel_crawlers.agencies.dalahoo.cli crawl \
  --db var/health/dalahoo-qualified/archive.sqlite3 \
  --catalog var/health/dalahoo-qualified/catalog.sqlite3 \
  --max-tours 9 --max-requests 20 --force-refresh \
  --url 'https://dalahoo.com/trip.cfm?id=33417' \
  --url 'https://dalahoo.com/trip.cfm?id=33670' \
  --url 'https://dalahoo.com/trip.cfm?id=33612' \
  --url 'https://dalahoo.com/trip.cfm?id=33617' \
  --url 'https://dalahoo.com/trip.cfm?id=33372' \
  --url 'https://dalahoo.com/trip.cfm?id=33375' \
  --url 'https://dalahoo.com/trip.cfm?id=33374' \
  --url 'https://dalahoo.com/trip.cfm?id=31359' \
  --url 'https://dalahoo.com/trip.cfm?id=19260'
```

Warm run used the same URL scope with `--max-requests 10`, omitting
`--force-refresh`. Shared offline command returned 0:

```bash
.venv/bin/python -m travel_crawlers catalog import dalahoo \
  --archive-db var/health/dalahoo-qualified/archive.sqlite3 \
  --catalog var/health/dalahoo-qualified/catalog.sqlite3 --max-tours 9
```

## Resource measurement

CLI records `time.monotonic`, `time.process_time`, and Linux `/proc/self/status`
VmHWM in fresh Python processes. Chrome/driver and entire service are excluded.

| Workload | Requests | Decoded bytes | Wall | CPU | Peak RSS |
| --- | ---: | ---: | ---: | ---: | ---: |
| Three listings + nine forced details | 12 | 1,454,193 | 17.628s | 0.941s | 75,720 KiB |
| Three listings + nine reused details | 3 | 972,116 | 4.197s | 0.645s | 72,324 KiB |

One active request, pool two, at least 0.8s pacing. Defaults 180 requests/600s;
hard configuration bounds 500 requests/1200s, 30s requests, five redirect attempts,
4 MiB decoded bodies, parser 100k nodes/150 depth, 500 listing IDs, 512 KiB grouped
raw payload and 501 lightweight frontier snapshot rows. No task fan-out or raw
archive loaded wholesale. Owned HTTP/SQLite resources close after CLI work; idle
identity/import starts no client, DB or background task. These observations are
not universal memory guarantees or exhaustive inventory.

## OpenSpec and limitations

Strict change validation passed. Normal validated archive synchronizes four
Dalahoo requirements and the complete retained sanitized-capture requirement
with two additional scenarios. Normal archive completed with validation enabled: four requirements added, one
modified, tasks complete. The new canonical Purpose placeholder was replaced
with the reviewed delta Purpose. `openspec validate --specs --strict
--no-interactive` passed **27/27 specs**; `git diff --check` passed. The change is
staged and committed by explicit task-owned paths only.

Remaining work belongs to another change: qualify more complete narrative routes,
foreign complete commercial totals and inventory/quotes if their source contracts
can be observed safely, and explicitly integrate/deploy Dalahoo in the Mini App.
No required observation/check for the restricted delivered scope remains pending.

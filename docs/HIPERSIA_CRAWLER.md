# Hipersia crawler

**Retired on 2026-10-12.** Hipersia is not an active registered agency. Shared
`travel-crawl hipersia` and `travel-catalog import hipersia` reject it. The
historical `HipersiaCrawler` implementation, sanitized fixtures, OpenSpec history
and private archives are retained for review. Direct Hipersia `crawl` and
normalization entrypoints reject execution; direct archive `status` and `verify`
remain read-only. The active shared catalog had zero Hipersia rows at retirement.
No deployed service was restarted as part of this source change.

The retained `hipersia` provider implements the shared `BaseTravelCrawler` contract. It collected the
public outbound (`menuId=5`) and inbound Iran (`menuId=7`) tour lists and their
numeric service detail pages. On 2026-10-11 those lists displayed six tours each.
This scope excludes visas, embassy appointments, standalone hotels/flights,
English duplicates, sitemap-only historical services and booking flows.

The archived collection and normalization procedures described below document
the previous implementation. They are disabled as active commands. Any future
reactivation needs its own OpenSpec change, fresh Playwright observation through
the existing operator Chrome/CDP session, a current availability and filter
congruence audit, and explicit registry/catalog/app enablement.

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
Streaming decoded response bodies are capped at 2 MiB before retaining oversized
chunks. HTML construction is limited to 25,000 nodes, 100 nesting levels and
2 MiB characters. These are payload/complexity limits, not a process RSS cap.
The default overall deadline is 300 seconds and total upstream attempt budget is
100, including robots, retries and redirects. Lists admit at most 20 pages and
20 pending page URLs each; detail admission is limited to 2,000 identities with
a SQLite cursor and fixed workers rather than a task per URL.
`--max-tours`, `--max-seeds`, `--max-requests`, `--operation-seconds`, `--max-pages`,
`--max-pending-pages`, `--workers`, `--delay` and at most two native root
`--seed URL` selections provide tighter limits. Only observed same-menu paging links are
followed; cycles are deduplicated and count mismatches retain partial status.
Exit 2 indicates partial/error/budget-limited collection or failed verification.
Reports distinguish actual HTTP concurrency and active workers, and include
decoded byte/attempt counts, elapsed/CPU seconds, peak RSS and RSS after client
closure. On Linux RSS uses `/proc/self/status` VmHWM; other platforms report their
`getrusage` measurement limitations.

The pool is created lazily on the first necessary request and closed at collection
end. A fully cached resume creates no client, makes no robots/list/detail requests,
and preserves original observation times. Use `--refresh` to observe source
changes; cached discovery is not a fresh inventory check. GET retries respect
bounded Retry-After/backoff; a source pause longer than 30 seconds stops this
operation as partial rather than retrying early. Cancellation/deadlines cancel
and join owned workers and close owned connections, leaving interrupted units
retryable. No browser automation or client survives routine collection.

The private archive stores immutable sanitized public HTML/facts, their hashes,
parser-version/checksum extraction caches, persisted page frontier/staged cards,
collection checkpoints, per-list membership and run reports. Forms, scripts,
event/data attributes, rating identity and bank-account tables are excluded.
Failures retain last successful evidence and retryable work. Refresh stages pages
before replacing membership atomically: malformed cards, missing counts,
request errors, mismatched totals and budgets preserve committed membership.
An empty inventory requires the recognized native structure and explicit zero;
it can mark previous products unlisted while retaining all details. Incomplete
inventories do not erase membership; complete inventory absence means unlisted,
never sold out. Shared normalization uses independent base checkpoints and
skips unchanged input with the same normalizer version. Offline imports migrate
additive archive tables and selectively re-extract referenced captures missing
the current parser version (`hipersia-html-v3`), without HTTP or Chrome. Original
captures and their times/hashes remain immutable. Legacy paging evidence absent
from old HTML fragments is preserved from original captured facts. Parser version
and current extraction hash are separate from original capture facts hash and the
normalizer version (`hipersia-public-v4`). Money, calendar, availability and route
fidelity remain preserved; v3 added structural relationship handling, and v4
maps owned filter facts and explicit meal vocabulary. See the
[Tours filter congruence audit](HIPERSIA_FILTER_CONGRUENCE.md) for unsupported
source facts and the prerequisites for later app enablement.

DOM relationships are captured before flattening: native card order/identity,
authored section and accommodation block parents, each hotel-night member's own
city/stars/nights/explicitly labeled meals, and price table/header/row/cell scope.
Published IDs are retained; local paths/ordinals belong to the enclosing capture
and parser version. They are not permanent cross-refresh hotel identities.
Named members in one evidenced list form one combination; different source
groups remain separate even when hotel labels repeat. Missing/generic members
remain raw unknowns, with partial flags, without inventing names or meals.

Rate/accommodation links require an explicit accommodation heading and structural
ownership or a unique published-ID reference. Current sampled tour-level rate
tables supply no such link and remain unbound to hotels. Table headers determine
price basis within the owned amount column. Rowspan/colspan and explicit header
references are retained with bounded grids (20 columns/span, 1,000 rows per
table); ambiguous/missing cells remain unpriced/partial with their raw content.
Unrelated labels or another table/body cannot supply a rate's basis. Separate
published programs are retained as separate contexts when one chronological
sequence cannot be established. Conflicting duration/date conditions remain
explicit; member display order alone does not establish itinerary order.

Group references and individual field evidence survive normalized catalog writes,
rereads and full JSONL exports. Normalized source identities also include parser
version, so different derived interpretations retain distinct source history.
Older sanitized captures omitted span/IDREF attributes: unavailable relationships
cannot be reconstructed by guessing. Replay is offline and preserves original
source rows/times/checksums. Hipersia offers still require confirmation and are
not newly published into the Mini App.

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
establish live inventory. `currently_offered` and `listing_checked_at` remain
unknown and `current_listing_urls` stays empty. Source-backed native publication
time/URLs remain separately in `extra_attributes.publication_listing`; this implementation
does not publish Hipersia offers into the Mini App. Exact date/party quotes, room
and child/infant rates are unsupported.

Development/debugging observation must continue through the existing known
Chrome/profile with Playwright/CDP and the shared browser lane:

```bash
PYTHONPATH=. .venv/bin/python scripts/audit_hipersia.py
PYTHONPATH=. .venv/bin/python scripts/audit_hipersia.py --errors-only
```

This creates one owned page, records public semantic traffic and representative
DOM facts, closes its page/listener and preserves Chrome/operator tabs. Outputs
are private under ignored `var/hipersia-audit/`. It audits two lists and eight
detail templates; it does not book or quote. `--check-errors` adds (or
`--errors-only` selects) a missing numeric service and controlled empty/drift
mutations of the native DOM. Those mutations are explicitly synthetic, not
source inventory observations. Fixtures are sanitized snapshots
under `tests/fixtures/hipersia/`. Tests:

```bash
.venv/bin/python -m unittest tests.test_hipersia_relationships tests.test_hipersia_lifecycle tests.test_hipersia tests.test_travel_crawlers tests.test_travel_catalog -v
```

The `preserve-hipersia-dom-relationships` OpenSpec verification records current
structural acceptance: fresh two-list/eight-template CDP comparison, saved/exported
group membership and uncertainty, synthetic multi-member/repeated-label/span/panel
regressions, and offline replay of 12 tours with all 30 legacy snapshot rows
unchanged. Live cutoff/resume used 2 + 14 requests, saved 12 tours and peaked at
65,896 KiB in that process (about 64.4 MiB). Cached resume made zero requests and
created no client; RSS remained resident after closure. These relationship variants
are synthetic acceptance fixtures, not observed Hipersia multi-hotel rates.

The earlier `revise-hipersia-resource-lifecycles` OpenSpec verification records
acceptance, resource measurements and limitations. On 2026-10-11, cold collection
saved 12 tours in 15 requests / 1,252,177 decoded bytes / 19.878 seconds / 0.252 CPU
seconds, with actual concurrency two. A two-attempt cutoff resumed in 14 further
requests; fully cached resume took 0.010 seconds with zero requests or clients.
The measured resume/cold/idle process peaked at 65,140 KiB (about 63.6 MiB), and
retained that RSS after closing the pool and two idle seconds; idle CPU over that
sample was 0.000193 seconds. Python/SQLite/runtime allocations remain resident.
These bounded development measurements exclude shared Chrome and the deployed
service; they do not promise zero idle RAM/CPU or a universal memory maximum.
Both lists and eight detail templates matched independent attached CDP facts.
A nonexistent detail returned HTTP 200 without service markup and was rejected;
nonempty native inventories required synthetic empty/drift acceptance states.
The original `add-hipersia-crawler` archive retains its earlier evidence.
Selected-list completeness is
not exhaustive website coverage or booking inventory confirmation.

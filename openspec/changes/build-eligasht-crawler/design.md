## Source contract and scope

The collector uses the anonymous public `api2.eligasht.com/api/tour/search`
contract observed in one owned, parked CDP context. The landing page starts the
same request with `searchKey:""`; unfinished replies return
`result.search.searchKey`, which the collector sends on bounded polls until
`result.isFinished`. A completed result exposes both flight legs, room stock,
room price, hotel metadata and `hotels.pagination.totalCount`. The source
accepts `pageSize=500`; `1000` produced no hotel pagination/items, so it is
rejected as an unsupported page size. Completed pagination, rather than an
arbitrary top-N, defines a collected result.

No return-flight/calendar endpoint was seen while opening the date picker; the
compact public page did not expose a `تغییر پرواز` control in the observed
result state and emitted no endpoint besides `/api/tour/search`. Therefore each
next-30-day check-in is explicitly queried for 3, 4, 5, 6 and 7 nights. This
is collection scope, not an inferred travel fact: each published offer keeps
only source-returned dates, flight segments, seats, room stock and price.
Every query is persisted as `positive`, `empty`, `pending`, or `failed`.

A source window qualifies only when the response is finished, both selected
flight legs have positive `remainSeat`, a room has a numeric source price and no
explicit source sold-out signal, and route/date/hotel/room/price ownership is
complete. `remainRoom=0` means supplier count unknown, not sold out. Source prices are observed
for the two-adult request and divided only to form an adult `per_person` amount;
they remain `from`, `partial`, time-sensitive and `requires_confirmation`.
No booking, login or payment request is issued.

## Bounds, shards and persistence

Five source-owned landing route seeds (`IST`, `AYT`, `DXB`, `KIH`, `MHD`) are
queried from Tehran. The 30-day × 5-night scope has 750 windows. A stable hash
assigns windows to four six-hour shards (about 188 windows per run), so all are
rechecked inside 24 hours. Each source window may require up to three 500-row
pages (the observed Istanbul 1,201-row result required three), yielding a
worst-case ceiling of 564 API requests/shard and 2,256/day. The runtime cap is
1300 requests / 1,800 seconds per shard, one pooled connection, at least
0.9-second pacing, 20-second request timeout and 3 MiB streamed response cap.
Measured response bytes, CPU and VmHWM are recorded with the bounded live run.

The archive is separate from catalog writes and stores query, a compact finished-search manifest
and terminal status incrementally; each API page is compressed into its own
archive row as soon as it arrives, so the collector never retains a full
hotel pagination set in memory. A budget stop is persisted as a failure;
it is never treated as empty. Offline normalization opens no HTTP connection.
Airport codes map only to reviewed city records. Nested source `segment` fields
own airport, airline, flight number and times; connection legs never create
stops.

## Cached interaction boundary

Periodic refresh is the only agency-network boundary. Each completed source
window is archived with its observation time and normalized into its owned
fixed dates, hotel and room option, outbound and inbound flights, flight-seat
counts, room capacity when published, availability state, and every
source-returned per-traveler price line. Party arithmetic shown by the app uses
those stored per-traveler lines only; a category or occupancy absent from the
source response stays unavailable rather than triggering a user-time lookup.

The v2 search and detail endpoints read the catalog/projection only. They never
call an agency URL or API. Cards and detail expose the cached observation time
and a sanitized public source URL so the traveller can confirm a dynamic rate
on the source themselves. Raw API payloads and source credentials never enter
the response.

## Unified Tours preview

The adapter exposes only evidence-supported filters, a Persian name and an
environment gate `ELIGASHT_TOURS_ENABLED=1` (default off). Refresh is wired
behind that gate. A staged catalog copy and preview server use a port other
than 8797; no shared catalog write is permitted. Any new stored projection
semantics will bump writer and reader together.

Every Eligasht window declares the future card family as exact source route plus
stay length. Its individual offers retain the owned date × hotel × room ×
flight relation. The current catalog writes one source window at a time; it
therefore records the family metadata now and waits for the shared
family-option projection before physically serving a combined card. It does
not introduce an agency-specific UI or merge facts from different offers.

## Availability correction

`remainRoom=0` is not itself a sold-out signal. The source can render an enabled
room-selection CTA and a priced card for that value, so it means the supplier
does not publish a room count. Current classification requires a completed
search, a numeric price, enabled source booking action, both positive flight
seat counts, and no explicit source sold-out signal. Positive `remainRoom` is
displayed as a count; zero is retained as unknown-count availability with a
confirmation label. Missing price, disabled/missing CTA, explicit `ناموجود` or
`تکمیل`, sold-out reservation state, or unavailable/offline booking remains
rejected with its exact archived reason.


## Audit correction: options, flights, and atomic generations

The observed room-selection request is a public `POST /api/tour/rooms` made
after an enabled `انتخاب اتاق و ادامه رزرو` row CTA. Periodic refresh will use
the completed search key, selected flight IDs and hotel ID from the same
finished search generation. It stores each returned room page in the archive
and normalizes each distinct room/board/price as a cached offer option. Room
expansion has its own bounded request and byte share inside the shard budget;
missing/failed room data never becomes a made-up rate.

Search pages are captured into an unpromoted generation. The crawler checks
page index/size, source total, search key, selected flight IDs and duplicate
hotel IDs before atomically promoting that generation; a failed refresh leaves
the prior complete generation readable. A resumed collection reuses completed
pages in its unpromoted generation. Safe transient HTTP failures (429, 5xx,
timeout and connection errors) retry with bounded exponential backoff, jitter
and Retry-After within the same request/time budget; attempts are retained.

The current search request represents exactly two adults. Its source amount is
retained as a fixed-party package total. A derived equal share may be shown only
as indicative, and `traveler_rates` remains unsupported: no child/infant or
other-party price is inferred. Flight segments retain airport IATA, city,
datetimes, airline code/name, flight ID, charter/scheduled state and baggage.
Hotel source area remains separate from its city. Display keys trim/collapse
whitespace while raw source values remain in archived evidence.

The `تغییر پرواز` panel needs a separate desktop CDP observation. No alternative
endpoint is assumed unless that observation exposes one. The owner-approved
crawl scope permits collection across Eligasht regardless of `robots.txt` or
terms status; `robots.txt` is not a collection gate. Collection remains gentle:
one pooled connection, bounded concurrency and pacing, with no login, booking
or payment action.

### Raw-generation retention and cached flight alternatives (2026-10-18 correction)

`348aebf` wrote every completed search page to `window_pages`, but its
`reset_pages()` deleted the only complete set *before* a replacement search had
validated.  The current archive at
`var/eligasht-live-fixed-20261018/archive.sqlite3` has 181 window manifests and
zero `window_pages`; its manifests intentionally omit hotel rows, so its
historic offers cannot be rebuilt offline.  The remaining three-page legacy
archive proves the legacy page schema is readable.  There is no pre-14:02
snapshot, so this investigation cannot attribute that loss to one later command.
It is an evidence-retention defect and requires recapture.

Each base capture is now an immutable generation.  The crawler promotes it only
when every page validates.  It retains the active complete generation and its
immediately preceding complete generation; it never deletes either before the
new generation is valid.  Raw room and flight-alternative responses are retained
with their source keys and observation time, bounded to those same two base
search generations.  Failed and incomplete generations are not promoted.

The owned desktop CDP observation found `POST /api/tour/search-flights` after
`get-tour-price`.  Its public request shape contains `hotelId`, `offerId`,
`searchKey`, `departureFlightId`, `getArrivalFlights`, and `filters` (`page`, `sortType`, `isAscending`, `filterGroups`); a second
owned observation proved that `offerId` equals the selected search row's
`room.roomId`, never the hotel id.  It is an
additive source layer: base search pages promote without it.  A rotating cursor
fetches at most 10 alternatives per window and 80 per six-hour run, after rooms.
At the required 0.9-second pace this adds at most 9 seconds per window and 72
seconds per run, plus response transfer.  Responses are cached against the
completed search key, selected flight ids and hotel/offer identity. The later
flight-delta observation below establishes that a returned amount is not by
itself a package price: a pair becomes price-bearing only when the same
response proves its selected zero baseline; otherwise it is a cached transport
option and the card says «قیمت با پرواز دیگر در سایت». No Mini App action calls
this endpoint.

Normalization reads promoted pages one at a time from the archive, avoiding a
second all-page payload copy in the crawler checkpoint.  The stored raw source
record remains a compact window manifest plus page generation references; every
page is decompressed only while it is normalized.  The target representative
Istanbul-window normalizer peak is about 100 MiB and the measured value is
reported with each recapture.

### Shard-0 recapture evidence (2026-10-18)

The fresh private archive `var/eligasht-shard0-recapture/archive-run5.sqlite3`
was collected with one pooled connection, 0.9-second pacing, 1,300 request and
1,800-second caps. It completed with 27 positive, 51 confirmed-empty, 6 pending
and 1 failed window out of 181 planned shard-0 windows. It retained 130 raw
search pages, 320 room responses and 80 alternative-flight responses. The live
run used 1,300 requests / 74,196,501 response bytes / 1,407.741 seconds / 65.144
CPU seconds, with a 343,112 KiB peak RSS.

Offline normalization made zero network requests and produced 78 products,
34,584 hotels and 38,787 offers: 34,264 default-room offers, 4,523 additional
expanded-room offers, across 320 fetched room pages (47 distinct hotel ids in
this bounded cohort) and 80 cached flight-alternative payloads. It took 62.707
seconds / 60.620 CPU seconds and reached 329,048 KiB VmHWM. This misses the
approximately 100 MiB streaming target: even though raw pages are consumed by
an iterator, one 1,200-row product still constructs and revalidates a complete
`NormalizedTourBundle` before the catalog transaction. The change remains
active; a follow-up must batch bundle validation/catalog persistence without
changing the route+stay product relationship.

### Base-first refresh budget and normalization memory correction (2026-10-18)

A six-hour refresh has two ordered phases. **Phase A** spends the entire shared
transport budget on every due source search window and all of its validated
pagination pages. It performs no rooms or flight-alternative requests. A hard
cap during this phase is a visible incomplete base cohort; Phase B is never
entered. **Phase B** runs only after Phase A has visited all planned windows,
and consumes only the remaining requests/time for rotating room then flight
expansion. Per-phase request count, bytes and elapsed time are recorded.

The 1,300-request Phase-A-only recapture on 2026-10-18 visited 140 of 181
windows (59 positive, 73 confirmed-empty, 8 pending) before the request cap.
It used 1,300 requests / 71,727,433 bytes / 1,300.127 seconds. Therefore the
base reserve is **1,800 requests and 1,800 seconds per six-hour shard**, with
0.9-second pacing and one connection. The observed 140-window rate projects to
about 1,681 requests for the complete 181-window shard; the 119-request margin
covers polling/retries without borrowing from Phase B. Four shards bound daily
base traffic at 7,200 requests and 7,200 paced seconds. On a worst-case base
run Phase B has no capacity, intentionally: searchable base offers take priority
over optional room and alternate-flight depth.

The current shared `BaseTravelCrawler` expects one complete
`NormalizedTourBundle` per source reference and `TourCatalog.save_bundle()`
serializes, validates and writes that complete bundle atomically. A 1,200-row
Istanbul window therefore retains the provider bundle, its JSON validation copy,
the catalog JSON copy, and SQLite-bound payloads simultaneously. The measured
329,048 KiB offline peak is evidence that merely making the source-page input
an iterator does not solve that contract-level accumulation. This change will
measure the retained layers and avoids new all-page collections in Phase B.
The smallest safe next shared change, if page-sized chunks are required, is a
batch-capable catalog transaction keyed by the stable route+stay product and a
reference-to-chunk membership manifest so a later smaller source page count
can retire orphan chunks. It must preserve one logical product/card family and
cannot be guessed in this provider-only change.

#### Memory profile, 2026-10-18

A clean-process profile of the largest retained Istanbul base window in the
private run-5 archive (three pages, 1,424 hotel records, 1,423 normalized
offers) measured: 57,936 KiB initial RSS; 58,056 KiB after `collect_tour`
(reference-only raw observation); 91,184 KiB after provider normalization;
143,220 KiB after the single shared `BaseTravelCrawler.validate()` copy; and
271,744 KiB VmHWM / 225,380 KiB RSS after `TourCatalog.save_bundle()` performs
its required second `NormalizedTourBundle.model_validate(bundle.model_dump())`
and serializes the catalog payload. Removing the provider-local redundant
validation avoids the former third large model copy, but catalog persistence
still exceeds the 100--150 MiB target.

The retained source-page iterator is therefore no longer the dominant memory
cost. The smallest safe shared follow-up is an explicitly trusted,
already-validated `TourCatalog.save_validated_bundle()` path for the base
orchestrator, retaining the agency-id invariant but avoiding its duplicate
model clone. If that remains above the target, add a catalog transaction API
that accepts deterministic product chunks and atomically publishes their
membership manifest only when all chunks are present. That shared API needs
its own OpenSpec change because it changes catalog persistence guarantees; this
provider change does not bypass validation or invent partial publication.

#### Fresh shard-0 base-first recapture (2026-10-18)

Private archive/copy only: `var/eligasht-shard0-recapture/run8/`. Phase A
visited all 181 planned windows before Phase B: 96 positive, 77
confirmed-empty, 8 pending, and 0 failed. It used 1,568 requests, 84,420,283
bytes and 1,446.918 seconds. Phase B then used the remaining 232 requests,
2,777,290 bytes and 285.489 seconds for 160 newly fetched room payloads and
40 flight-alternative payloads. The capped run ended cleanly at 1,800 requests
/ 87,197,573 bytes / 1,792.396 seconds, with one active pooled connection,
0 retries, 66.077 CPU seconds and a 311,280 KiB process VmHWM. The collection
RSS stayed about 74 MiB through Phase A; the final VmHWM again includes offline
normalization/catalog persistence.

The promoted base archive contains 41,643 hotel rows. Its source classifier
accepted 41,348 default room offers; it rejected 246 rows for a source flight
with no positive seat and 49 implausible-price rows. Cache expansion replaced
189 defaults with 2,497 room-option offers (2,308 options beyond those
replaced defaults); 41,159 published offers retain only the source default
room. Total published offers are therefore 43,656. The cache holds 192 room
response rows (160 requests were newly performed in this run; prior/fresh
rows can be reused) and 40 cached flight-alternative response payloads. The
private catalog contains 173 source-window products (96 positive plus 77
empty) and 43,656 offers; only source-positive products carry offers.

### Cached flight-alternative normalization and retry coverage (2026-10-18)

The independent re-audit observed public `search-flights` responses for a
selected hotel and room: 13 Istanbul and 6 Kish alternatives, each carrying an
alternative flight id, `totalPrice`/`adultTotalPrice`, `remainSeat`, charter
state, date/times, airline and airport fields. The existing archive already
keys each response by the completed search key, selected flight ids, hotel id
and default room id. The later desktop observation corrected their meaning:
`totalPrice` is a signed selected-flight delta and `adultTotalPrice` is a
flight-fare field; neither is a package total.

Each cached alternative emits a separate transport option. It only emits a
price-linked package offer if that same response gives the selected flight id
with a zero delta in the same currency; its hotel-room package total plus the
signed delta becomes the fixed two-adult `per_booking` price. The derived
per-person line remains explicitly indicative. Without the baseline the
alternative remains a transport-only option with a non-package delta. The
selected search pair remains the default transport and unchanged offer.
Alternatives absent from the bounded cache are not invented; the product
continues to declare partial source flight expansion.

The transport client already retries public transient 429/5xx and connection
or timeout failures within its request/time budget, with numeric `Retry-After`
and bounded jitter. This change adds deterministic fixture coverage for those
paths and for non-retryable malformed JSON.

#### Offline flight-alternative verification (2026-10-18)

This earlier count is superseded by the 2026-10-19 correction below because it
had treated the relative deltas as package totals.

### Flight-delta package-price correction (2026-10-19)

A new owned, parked desktop CDP observation of the public Istanbul and Kish
flight chooser established that `POST /api/tour/search-flights` is a flight
alternative API, not a hotel-package-price API.  The selected outbound flight
is present in the returned list with `totalPrice.amount: 0`.  Its displayed
successors are explicitly rendered as signed additions such as
`+ ۱۴٬۵۰۰ بیشتر` (Istanbul) and `+ ۸۶٬۸۰۰ بیشتر` (Kish).  Those amounts match
`totalPrice`; `adultTotalPrice` is a separate flight fare field and is not a
package total.  Opening the Istanbul chooser also called
`/api/tour/get-tour-price`, whose `result.price` matched the selected hotel's
listed two-adult package total (135,427,400 toman in the observed row).

An alternative can therefore become a cached package offer only when the same
cached response contains the selected outbound flight, identified by the
finished search's selected-flight id, with a numeric zero baseline in the same
currency.  Its fixed-party package amount is then the selected hotel-room
package amount plus `(alternative.totalPrice - selected.totalPrice)`.  A
negative signed delta is retained only when the source supplies it; it may
legitimately lower that package amount.  `adultTotalPrice` never substitutes
for either package total or delta.

When that selected-flight baseline, currency agreement, or a sane resulting
package total is absent, normalization retains the positive-seat alternative
as a `TransportOption` with a signed, non-package `flight_price_delta` fact.
It deliberately emits no price-bearing offer, so the delta cannot influence
package minimum prices, price filters, or ranking.  The selected cached offer
continues to be the usable package choice.  This remains fully periodic:
Mini App reads only the archived response, the observed timestamp, and a
public confirmation URL; it makes no Eligasht request per interaction.

### Production-readiness scheduled refresh (2026-10-27)

The shared six-hour service assigns Eligasht by the UTC slot
`floor(hour / 6)`, yielding shards 0--3 once each 24 hours.  Each source-owned
route/date/nights window has a stable shard assignment, so every planned
current window is attempted within that period without a daily full sweep.
The scheduled command uses one pooled anonymous client, concurrency one,
at least 0.9 seconds between attempts, `--max-requests 2400`, and
`--seconds 2400`.  The measured shard-0 capture consumed 1,800 requests in
about 30 minutes; the release rehearsal demonstrated that a 1,800-request cap
left 14 planned windows unvisited, so a 40-minute cap is required to finish
the largest observed shard while remaining well inside a six-hour interval.
The hard schedule ceiling is 9,600 requests and 9,600 wall-clock seconds per
day. Retry/`Retry-After` behavior remains inside
that request/time budget.  The owner-approved crawl scope makes robots.txt
non-gating; no login, booking, or payment request is performed.

Base search pages always promote independently of additive room/flight work;
pending or confirmed-empty source windows are healthy rotating coverage when
their archived reason is retained.  Only an incomplete/failed crawler process
marks Eligasht `source_failed`; this agency result never changes another
agency's status.  A disabled `ELIGASHT_TOURS_ENABLED` registry entry invokes
nothing and leaves existing catalog evidence untouched.

The raw streamed large-window measurement was 67,080 KiB VmHWM, while the
shared `TourCatalog.save_bundle` persistence path previously raised an
Istanbul workload to roughly 311--325 MiB and the complete refresh service
observed 920 MiB with other agencies.  The proposed transactional batching
change remains separate because it changes shared catalog persistence.  This
phase retains a per-Eligasht crawler hard request/time/response bound and
records actual process VmHWM during the copy-only rehearsal; it does not claim
that the service-wide 920 MiB peak is an Eligasht-only bound.

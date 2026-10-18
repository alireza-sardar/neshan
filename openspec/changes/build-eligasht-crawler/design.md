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
endpoint is assumed unless that observation exposes one. `robots.txt` returned
403 in the independent audit and remains unverified; this design infers no
permission from that response.

### Cached dynamic choices and bounded room expansion (2026-10-18 audit correction)

Each completed search generation is written page by page and promoted only after its page indices, source total, selected flight ids and hotel ids validate. The previous active generation remains readable during a failed replacement. For every promoted hotel row, the crawler calls the observed public room endpoint with the completed search key, hotel id and selected flight ids, persists the response in the same generation, and emits each source room/board/price as a cached offer. The Mini App reads only the catalog/projection; it never requests Eligasht during selection or party calculations.

The current room expansion ceiling is 500 hotels per source window. A window that exceeds this bound is retained as an unpromoted capture failure rather than publishing incomplete selectable choices. This is intentionally fail-closed pending an observed bulk-room endpoint or a larger measured shard budget. Source `remainRoom=0` means unknown inventory when its priced room CTA is enabled; it is not sold out. Positive stock is retained. Search results use the exact two-adult package total as a fixed-party price, plus a clearly flagged indicative split solely for existing catalog comparison; no child or infant rate is inferred.

Desktop observation on 2026-10-18 exposed a `تغییر پرواز` control but the re-rendering page did not expose an alternative-flight API in the bounded, no-login probe. Selected flight-pair facts are cached; alternatives remain unsupported until observed. `robots.txt` returned 403, so permission is unverified.

### Nonblocking room enrichment (review correction, 2026-10-18)

Search-page capture is the base generation. Once every source page validates, it is promoted and every accepted hotel’s embedded default room remains publishable immediately. Room expansion is a separate additive generation keyed by `(window, completed_search_key, selected flight ids, hotel id)`. It cannot change base visibility or erase an old expansion. A missing or expired expansion falls back to the embedded source room and carries `room_options_status: "partial_source_site"`, which the generic card renders as «سایر اتاق‌ها در سایت».

At 0.9-second pacing, a 1,201-hotel Istanbul window costs about 1,081 seconds (18.0 minutes) and roughly 1,201 room requests for a complete expansion. The default per-window expansion budget is 40 hotels; the per-run budget is 320 room requests, adding at most 288 seconds (4.8 minutes) before response time. Source-rank order is rotated by a persisted cursor. At 320 requests per six-hour run, a 1,201-hotel window completes in at most four refreshes (24 hours), which exceeds the 20-hour room-data freshness target; stale expansion is discarded and the cached default room remains published. This is an explicit partial-options contract, not a false complete room list. A later bulk-room endpoint observation is required to improve the cycle.

A second owned desktop CDP observation on 2026-10-18, after a settled render, clicked the visible «تغییر پرواز» control and observed `POST /api/tour/search-flights` after `get-tour-price`. The public request has the source fields `hotelId`, `offerId`, `searchKey`, `departureFlightId`, `getArrivalFlights`, and `filters`. It establishes that alternatives exist, but the crawler does not yet expand them because doing so adds a request family per hotel; selected source flight pair remains the cached published option. This is recorded as an incomplete capability rather than fabricated alternatives.

Offline re-normalization of the legacy 99-positive-window archive made zero upstream requests but found no retained `window_pages` rows; it processed 177 references without offers. Those older manifests cannot be repaired offline and require bounded recapture.

Legacy archive finding: `eligasht-live-fixed-20261018/archive.sqlite3` presently has 181 `windows` rows but zero `window_pages` rows, including its 99 positive windows. The raw stored manifest also has no hotel items, so it cannot rebuild the historical 35,990 offers. The three-page `eligasht-stream-measure` archive proves the legacy schema itself was readable; a migration now sets legacy `generation=''` pages as active. There is no before-image of the fixed archive, so this audit cannot attribute the missing rows to a particular historical operation. It is a required bounded recapture, not an offline repair.

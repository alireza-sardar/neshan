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

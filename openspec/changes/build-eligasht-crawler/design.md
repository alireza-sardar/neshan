## Source contract and scope

The collector uses the public `api2.eligasht.com/api/tour/search` shape observed
through an owned parked CDP context. A source window qualifies only when the
response is finished, both selected flight legs have positive seats, a room has
positive stock, and route/date/hotel/room/price ownership is complete. Search
results are not a guaranteed price: source guarantee metadata controls the
display label; non-guaranteed prices remain time-sensitive and retain observed
time. No booking, login or payment request is issued.

Discovery obtains only source-published route/date/night choices. The next
30-day horizon is partitioned by the six-hour refresh shard; every discovered
date/night combination must be either published or represented by an explicit
empty/pending/failed reason. Page count, not an arbitrary top-N, terminates
each completed search. Search request fields mirror the observed page request;
no additional position or inventory filters are added.

## Bounds and persistence

One lazy pooled anonymous HTTP client has concurrency 1, minimum 0.9-second
pacing, 2 MiB streamed response cap, 20-second request timeout, 300 request /
20-minute run caps, and a bounded archive row size. A six-hour shard has a
75-request, 150 MiB/day budget at the same pace. Source facts are saved per
route/date/night/page before normalization. Offline normalize reads only the
archive and reports `recapture_required` when it lacks a required capture.

Rows group into one product per route+hotel+nights; date/room alternatives are
offer options. Stock-zero, flight-zero, unfinished, empty, invalid-price and
missing-route rows remain in the archive with reasons. Exact source labels and
field paths are retained as provenance; airport-to-city mapping uses reviewed
code mappings only. Connection legs never create stops.

## Unified Tours preview

The adapter exposes only evidence-supported filters, a Persian name and an
environment gate `ELIGASHT_TOURS_ENABLED=1` (default off). Refresh is wired
behind that gate. A staged catalog copy and preview server use a port other than
8797; no shared catalog write is permitted. Any new stored projection semantics
will bump writer and reader together.

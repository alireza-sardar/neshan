# Tahagasht live quotes and HTTP collection

Implemented 11 October 2026. Development and isolated local app verified; deployed services were not restarted.

## Supported quotes

Current online search cards expose an authenticated date/party quotation form. Select an exact source origin, future Gregorian departure/return dates (1–30 nights, departure within 365 days), 1–3 explicitly allocated rooms and at most nine travelers. Each room supports 1–4 adults and at most three children. Child ages are integer 1–11; the source treats ages 1–2 as INF and 3–11 as CHD. Initial scope is IR nationality, IRR and Economy. Unsupported bed/price-line selections and static/group advertisements return unsupported rather than invented options.

The provider and app use anonymous `POST /api/rest/airhotelsearch`, then `POST /api/rest/hotelrooms` for one selected hotel. Airline, airport/city scope and available hotel tags come from the published card, not its title. Source multi-airport scope is retained; exact airport cards are not broadened to nearby airports. A missing matching airline returns unavailable. When requested hotel tags are absent from all returned hotels, the association stays explicitly unverified/partial.

Flight itinerary `equivFare` (fallback `totalFare`) is for the whole party and round trip. Room `finalAmount` (fallback `amountAfterTax`) covers all selected rooms and nights. UI displays the separate components, room names/meals and the source display sum, without dividing into an inferred per-person room rate. IRR is displayed in toman at 10:1, without foreign-exchange conversion. Both source flight fare fields remain available. Missing amounts suppress the combined sum. `complete_total` remains absent and confirmation is required before payment; quotations are observations, not bookings.

`POST /api/tours/{id}/quote` requires the existing signed session and CSRF token. Inactive/stale catalog tours cannot initiate collection. Quotes consume no Maps quota. The shared provider `quote(QuoteRequest)` supports the same observed online configurations; static and group flows remain unsupported. Dates and parties do not alter published catalog offers.

## Resource limits and lifecycle

- Recurring public HTML/category collection defaults to pooled anonymous HTTP; entity extraction is offline Python. No Chrome tabs are opened by this transport. `--transport browser` explicitly selects the attached compatibility path, with the shared browser lane and owned-page cleanup.
- At most two HTTP connections/workers; starts at least 0.8 seconds apart; response stream <=8 MB, <=60 seconds per request, quote <=150 seconds. GET retries once for throttling/server errors; quote POSTs are not retried. Same-site HTTPS scope only; API redirects are rejected.
- Two independent quote jobs admitted; identical requests coalesce. No unbounded queue. Public outputs <=50 hotels, 20 flights and 30 room offers, with explicit truncation/partial state; serialized output <=512 KB.
- At most 32 compact results cached for <=120 seconds. A timer removes expired results during idle time. Source observation time is preserved on cache hits. The pooled client closes at app shutdown; standalone provider quotes close their owned client after work.
- Compact private observations are separate in `var/tahagasht/live-quotes.sqlite3`, mode 0600, capped at 256. Opaque hotel contexts/booking data live only inside the request and are absent from stored results and UI.
- Category filters run baseline and upcoming for every exact origin, retaining independent qualifying baseline evidence if upcoming is empty. HTML pagination only reveals cards already present in the complete response. Unexpected markup/schema is a health failure, not an empty successful catalog.
- SQLite discovery/frontier and normalization checkpoints persist incrementally; provider discovery streams rows. Requests default to a 10,000 budget; category origins <=32, sitemap graph <=500, HTML nodes <=100,000/depth <=150. Budget cutoff retains completed categories and makes unfinished work immediately resumable. Sitemap discovery is staged before membership changes.

Idle RAM is not zero: the app/catalog, connection pool and unexpired bounded cache still occupy memory. Crawl/quote parsing uses CPU during active work; idle cache expiry performs only a small cleanup. The existing Google/Neshan browser lifecycle is unchanged.

## Commands

Use the existing environment and archives. A bounded diagnostic run is not exhaustive.

```sh
.venv/bin/python -m travel_crawlers.agencies.tahagasht.tours --workers 2 --delay 0.8 --max-seeds 3 --max-requests 100 --no-follow-items
.venv/bin/python -m travel_crawlers.agencies.tahagasht.entities
.venv/bin/python -m travel_crawlers.catalog_cli import tahagasht
.venv/bin/python -m travel_crawlers.agencies.tahagasht.crawl report
```

`--refresh` revisits current categories; without it, completed seeds resume unchanged. `--retry-failed` retries failed work. Missing linked detail pages are collected unless `--no-follow-items`; `--transport browser` is an explicit rollback transport. Refresh and import are separate from quotations. No whole-date inventory sweep is performed.

## Evidence and limits

Fresh known-profile CDP traced hotel-specific Istanbul, domestic Kish and Mahan-specific Shiraz templates on 13–16 October, two adults/one room. Six anonymous combined/room replays returned HTTP 200, including nested empty domestic rooms. Browser tabs were preserved. Selected hotel/flight constraints and monetary semantics were checked against native DOM and website components.

Five HTTP quote requests were then exercised: those three templates plus child age seven and two rooms. Exact tagged Taxim Hill rooms were returned; domestic rooms lacked package tag association and remained partial; the Mahan-only query had no matching flight and remained unavailable. Child and two-room requests returned rooms. Nine upstream POSTs, 4,530,058 response bytes, 54.790 seconds elapsed, 0.156 seconds process CPU; no browser used. Choices are capped and not exhaustive. Quote peak RSS was not usable from `getrusage` because its inherited startup high-water mark was unrelated to current process memory.

HTTP collection cutoff/resume: Europe five eligible cards, Portugal explicit empty, domestic 24 across five origins. A 12-request cutoff retained the first two completed categories and left domestic pending. The subsequent 29-request capped run completed domestic and two further categories (outboard: 176 eligible/189 raw, emirates: empty). Across both runs: 41 requests, 7,640,810 bytes, 34.791 seconds elapsed, 4.464 seconds CPU, **115.86 MiB process VmHWM** (`/proc/self/status`). `getrusage` incorrectly inherited 1,924.37 MiB, so that value is not used as the collector peak. These figures include discovery/parsing/SQLite and exclude shared Chrome, and are measurements of this workload, not universal performance guarantees.

Source facts were compared using attached-CDP DOM parsing on every latest archived item URL (297 pages, 296 detail templates, one redirect). URL serialization/sanitization differences are normalized during comparison. Six fresh HTTP pages cover Europe, Portugal, domestic, Kusadasi and two WordPress articles; source-derived entity facts match the browser extractor. The initial extensionless article URLs redirected outside accepted HTTPS scope; canonical trailing-slash URLs succeeded. This does not prove arbitrary future source templates.

Local authenticated UI/API checks cover widths 320/390/1280, Persian child input, price basis and expiry, quota isolation, no overflow or page errors, and preserved operator tabs. Source fixtures provide deterministic UI verification; that UI check sends no source requests. Raw sanitized diagnostic evidence and screenshots are under `var/health/tahagasht-live-quotes/`, not committed. No all-date/sitewide quote scan or production deployment was performed.

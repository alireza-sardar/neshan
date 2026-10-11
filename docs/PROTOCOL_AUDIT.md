# Neshan browser protocol audit

Audited on 2026-10-07 using the operator-provided Google Chrome CDP session at
`http://127.0.0.1:9339`. The existing persistent profile was used in place; no
browser identity was copied or newly launched by Playwright.

## Capture and evidence

A navigation, Persian pharmacy search, and opening the first place's details
produced a protected HAR at `var/audit/search-pharmacy.har`:

- 402 Neshan-domain response entries;
- 9,765,694 captured response-body bytes;
- zero WebSocket connections in this capture;
- response bodies from the map UI, public place details, and static map assets.

The capture listens before navigation. It excludes third-party analytics and
cookie/authorization headers. Search request identities are redacted from the
decoded request evidence. Content-size budgets and unavailable bodies are
explicitly labelled. HTTP version and unavailable timing details are marked as
unknown/placeholder values; the capture is a content audit, not a timing study.

The HAR remains ignored runtime data. This document records protocol structure
and aggregate evidence rather than browser credentials or account data.

## Public API and web API

The linked [public Search API documentation](https://platform.neshan.org/docs/api/search-category/search/)
describes `GET https://api.neshan.org/v3/search`, an API key, and a JSON `q`
parameter containing a term and a reference coordinate. It documents a maximum
of 30 results per request.

The observed map web app uses a separate endpoint:

```text
GET https://neshan.org/maps/pwa-api/neshan-search
    ?body=<Base64 of encodeURIComponent(JSON request)>
    &search-in-bound=true|false
```

The decoded request has this shape:

```json
{
  "uuid": "<browser-generated identity>",
  "term": "<query>",
  "zoom": 12,
  "limit": 30,
  "filters": {},
  "night": false,
  "location": null,
  "center": {"x": 51.4, "y": 35.75},
  "boundary": {
    "south_west": {"x": 51.39, "y": 35.74},
    "south_east": {"x": 51.41, "y": 35.74},
    "north_east": {"x": 51.41, "y": 35.76},
    "north_west": {"x": 51.39, "y": 35.76}
  }
}
```

`x` is longitude and `y` is latitude. The observed browser request included
`X-Client-Version: 2035`, `Content-Type`, and a browser identity header. The
implementation reads the client version from each observed UI search, rather
than hard-coding it. Subsequent searches performed with same-origin browser
`fetch`, `credentials: include`, and the observed client version succeeded.
They required no exported API key, cookie, or bearer.
The production crawler preserves the UI-observed browser UUID for subsequent
tile requests, keeping one browser identity throughout a batch. That UUID is
ephemeral and is excluded from the output and checkpoint database.

## Response envelope

Search and the observed PWA metadata endpoints return `text/plain;charset=UTF-8`.
This is a reversible encoding/obfuscation wrapper, not cryptographic encryption.
The shipped web application's decoder (module `32165` in the audited main
bundle) implements:

1. Remove the first 28 characters and last 28 characters.
2. Read the decimal rotation offset after the final `@`.
3. Remove that marker and offset.
4. Move the first `offset` characters to the end.
5. Base64-decode the resulting string as UTF-8.
6. Parse JSON.

The decoded search object contains:

```text
id
items[]
smartSearch { term, title }
autoSearch { isEnabled, maxZoom, minItemCount }
iconBaseUrl
filter { quickAccess[], hasAnySelected }
```

Each place item includes identity, title, subtitle/address, category/type,
`location {x,y}`, zoom, `crowdId`, icons, ratings, and optional images/actions.
Action metadata can contain a published phone or website. Place links in the
observed DOM use `/maps/places/{crowdId}`. IDs are preserved for deduplication;
rendered text is not used to reconstruct coordinates or search output.

Basemap and POI vector tiles are separate binary resources, observed with the
prefix `7a e4 59 46 39 6b 37 70 58 34`. The search feature obtains locations
from decoded search JSON and does not need the tile codec.

## Observed endpoint families

| Endpoint under `/maps/pwa-api/` | Purpose / observed shape |
|---|---|
| `neshan-search` | Query results, search controls, filters |
| `dynamic-search-chips` | Search-category shortcuts |
| `general/online-config/config` | Configured map markers |
| `explore-for-city` | City/area metadata and center |
| `weather/v2/summary` | Weather and air pollution |
| `banners/main-page` | Main-page banner data |
| `spotlight/home/{zoom}/{lat},{lng}` | Recommended lists with `totalPages` |
| `info/v2/{crowdId}` | Place identity, coordinates, rating, brief/expanded content |
| `breadcrumbs/poi/{crowdId}` | Place/category breadcrumb data |
| `branches/same-city/{crowdId}` | Related branch list |
| `similar-places/{crowdId}` | Similar place items |
| `related-layers/{city}/{type}` | Related categories |
| `info-photos-reviews/v2/{crowdId}/poi-photo/...` | Place photos; pagination fields |
| `info-photos-reviews/v2/{crowdId}/poi-review/...` | Published reviews |
| `spotlight/v2/{lng},{lat}` | Nearby recommended lists |
| `search-log/v8/{searchId}` | UI search-result telemetry |

The loaded frontend bundles additionally reference search suggestions,
city-layer lists, branch/bazaar/transportation lists, municipal metadata, and
account/session routes. Those references establish code paths, not exercised
API contracts. Account routes were unnecessary for the search implementation.
Pagination fields observed in photo/recommendation endpoints do not establish
pagination for the generic query-search endpoint.

## Coverage findings

- Both `limit=30` and `limit=100` returned 30 items for the bank query.
- No search count-total, offset, next page, or cursor was observed.
- In one rectangle test, only 21 of 30 returned points were inside the requested
  bounds even with `search-in-bound=true`.
- Opening the search panel and selecting results changes map position and can
  cause another search. The implementation correlates the seed response to the
  exact submitted query and uses explicit tile bounds thereafter.
- Sidebar/result panel DOM links can have their parent intercept pointer events;
  clicking the enclosing heading opened the place-detail UI in the audit.

The crawler searches a baseline geographic grid, refines capped cells, filters
coordinates itself, and reports pending/saturated cells. Because the service is
a ranked search with no authoritative total, `exhaustive` remains `false` even
when every scheduled cell has been read. “All of Iran” defines the search area;
it cannot establish a guarantee that every matching place is discoverable.

## Live acceptance

- A bank query in `[51.39, 35.74, 51.41, 35.76]` produced 62 distinct locations
  from five tile reads, compared with 30 from one read.
- A five-tile Iran pharmacy run returned 120 distinct locations with 16 pending
  tiles.
- HTTP acceptance returned those 120 locations, then resumed for three additional
  tile reads and returned 180 locations. Total successful reads advanced from
  five to eight, and all earlier place identities were retained.
- Checkpoint database permission was `0600`.
- The existing operator Chrome tab remained open after the owned pages closed.
- Eleven offline tests passed, including failure retention, resume, baseline
  sparse-query coverage, HTTP validation, and serialized browser access.

## Robustness and enrichment update (0.2.0)

The user's 51-read pharmacy output contained 1,141 distinct places, 405 phones,
45 websites, and 786 ratings. Its stored error was HTTP 429. Forty-eight of those
51 reads returned at least 30 items; the old terminal-saturation counter of zero
therefore did not describe the cap encountered by parent cells. No output address
mentioned Tehran. Suspicious wheel-balancing and wastewater-facility titles also
had the pharmacy label in live place details, confirming a source classification
issue rather than a normalization substitution.

A live category-page capture established the shipped frontend's read contract:

```text
GET /maps/pwa-api/lists/city-layer/v3
    ?body=Base64(encodeURIComponent(JSON.stringify({type, center:{x,y}, size:50})))
```

The Tehran pharmacy page returned 50 places (`items`, `iconBaseUrl`), all absent
from that user output, with phone and photo data. No category pagination or total
was observed. This supplements exact category queries and is not an enumeration
contract for arbitrary text queries or every place in a city.

Implementation now shares a process lane and persistent rate controller per CDP
port. It uses three-second initial pacing, Retry-After-aware bounded retries,
persisted cooldown, visible partial errors, and backward-compatible SQLite
migration with a pre-migration backup. Pending baseline parents are expanded
without network reads; major-city cells are prioritised before dispersed remaining
cells. Completed data is preserved, sightings merge fields, and provenance records
capture times and source kinds. Photo/review retrieval has separate budgets,
bounded pagination, cache expiry, and explicit truncation metadata. Detail `type:
poi` is not substituted for the search's category type such as `pharmacy`.

Live acceptance using **a copy** of the user's checkpoint:

- Four discovery reads (two category and two generic) grew 1,141 locations to
  **1,300**, retaining every original `crowd_id`.
- The controlled request counter was five including the UI seed; no retries or
  HTTP 429 occurred in this bounded test.
- Search responses at or above the nominal cap are treated as capped, even when
  a response contains more than 30 items.
- Original `locations.json` and its query checkpoint were preserved during tests.

A separate one-place full-enrichment acceptance for
`952a4fcb5a4b58d40399a907ad77d0a9` completed seven resource reads:

- public phone, fuller address, today's hours and seven weekday schedules;
- city/category breadcrumbs;
- one photo and three reviews;
- an empty branch list, five similar places, five related categories;
- capture/page metadata and field/source provenance.

Acceptance outputs are under ignored `var/acceptance/enhanced/`. These bounded
runs verify the contracts and resume behavior; they do not establish nationwide
completeness or a sustainable service rate for long crawls.

## Province selection update (0.3.0)

Province names now resolve locally in English or Persian against the bundled
31-feature Iranian subset of Natural Earth's 1:10m admin-1 GeoJSON. Common name
variants, case, Persian/Arabic letter variants, spacing, province prefixes, and
English diacritics are normalized. The names and geometry have a canonical
identity; English and Persian inputs share a checkpoint, and province searches
have a separate checkpoint namespace from existing nationwide searches.

The selected province polygon controls tile intersection, category-center
selection, and result-coordinate filtering. Its default baseline depth is three.
Optional bounding boxes are intersected with the province extent and rejected
when they do not intersect its polygon. Province boundary data is approximate;
no claim of survey precision or exhaustive search is made.

Thirty-seven offline tests passed, including bilingual API input, name listing,
checkpoint identity, rejection before browser access, and a Karaj point that is
inside Tehran's bounding rectangle but outside its province polygon. Applying
the mask to the earlier 1,300-place acceptance capture selected 81 places.

A new live search was attempted, but the shared browser lane correctly reported
that an existing operator crawl was active. No concurrent browser requests were
made for this validation. Existing live protocol acceptance from 0.2.0 still
supports the endpoint contracts; this update adds a local geographic constraint.

Source: [Natural Earth province data](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_10m_admin_1_states_provinces.geojson).

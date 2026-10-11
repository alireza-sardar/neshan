# Global Google Maps coverage

Google Maps searches can target a country, a state/province/region within it,
or the worldwide catalog. Country and region lookup uses bundled boundary data;
it works offline and does not require a geocoding API key.

## Search a selected area

```bash
# A US state
.venv/bin/google-maps-search 'coffee shop' \
  --country US --state California \
  --max-requests 100 --enrichment full --enrich-requests 500 \
  --output california-coffee.json

# A Canadian province
.venv/bin/google-maps-search 'pharmacy' \
  --country Canada --province Ontario --output ontario-pharmacies.json

# A main French region
.venv/bin/google-maps-search 'restaurant' \
  --country FR --region 'Île-de-France' --output paris-region-restaurants.json

# A UK constituent country
.venv/bin/google-maps-search 'hotel' \
  --country UK --region Scotland --output scotland-hotels.json
```

`--state`, `--province` and `--region` select the same kind of geographic filter.
Supply one selector. Country selection is required for non-Iran regions; omitting
the country selects Iran. Names are resolved within the selected country, so
`Ontario` cannot be selected for the US.

Country names, source country codes and available ISO codes are accepted.
Examples: `US`, `USA`, `United States`, `آمریکا`; `CA`, `Canada`, `کانادا`.
Region names and codes also support supplied multilingual aliases, accents and
optional “State of”/“Province of” prefixes. `CA`, `US-CA`, `California` and
`کالیفرنیا` resolve to the same US state. Translation availability depends on
the source. An ambiguous alias is rejected; use the catalog's unique `code`.

Google UI language remains `en` or `fa`. The query itself can contain any language.

An optional `--bbox WEST SOUTH EAST NORTH` narrows a selected area while retaining
polygon filtering. `--scope bounds` is for an explicit rectangle without country
or region selectors. Country selection uses the default command directly or
`--scope country --country ...`.

## List countries and main regions

```bash
.venv/bin/google-maps-search --list-countries
.venv/bin/google-maps-search --country US --list-regions
.venv/bin/google-maps-search --country Canada --list-provinces
.venv/bin/google-maps-search --country France --list-regions
.venv/bin/google-maps-search --country UK --list-regions

# Include the supplied finer units as well
.venv/bin/google-maps-search --country France --list-regions --region-kind all
```

The country catalog contains **258 countries/territories/source map areas**.
Each entry reports `region_count` for its main selectable regions, `admin1_count`,
`regional_group_count` and `regions_available`. These are catalog counts, not
counts of Google search results. Some small disputed map areas have no named
regional layer; they support country searches and report zero regions.

The regional layer contains **4,653 selectable boundaries**: 4,589 named source
administrative units and 64 larger region groups; main listings total **4,147**.
Natural Earth's administrative
level differs between countries. Main listings use the supplied larger groups
for France, Spain, Italy, Belgium and the UK, and the source administrative units
elsewhere. France lists 18 regions; the UK lists England, Scotland, Wales and
Northern Ireland. The US lists 50 states plus Washington, DC; Canada lists 13
provinces/territories. Finer French departments and UK local units can still be
selected directly by their names or codes.

`--region-kind` accepts `main` (default), `all`, `admin1` or `regional_group`.
Every returned region includes its kind, public names, unique code and parent
country. Available ISO subdivision codes are used where unique; otherwise the
catalog exposes a Natural Earth source code. It does not invent missing names
or promise that source codes are current official ISO assignments.

## Worldwide search

```bash
.venv/bin/google-maps-search 'pharmacy' --country all \
  --max-requests 1000 --enrichment full --enrich-requests 2000 \
  --output worldwide-pharmacies.json
```

`--scope world` is equivalent. Worldwide mode starts with a root rectangle for
every catalog area, including tiny countries. Its default baseline depth is 2,
planning 16 child rectangles per country root (4,128 initial tiles for the full
catalog); tiles without land are skipped. Country roots can overlap. Search
results are deduplicated by stable place identity. An optional bbox limits which
country roots are planned and clips them to the rectangle.

Country-only searches default to depth 4 and region searches to depth 3. Dense
or limited tiles are refined up to `--max-depth`. Country/region queues prioritize
tiles containing supplied local population centers. Worldwide results are
filtered against the union of bundled country polygons.

An action budget can end before every country is reached. Repeat the command
to resume. `coverage.country_roots_planned`, `pending_tiles`, limited tiles and
the action counters describe the configured work, not complete global coverage.

## HTTP API

```http
GET /countries
GET /regions?country=US
GET /regions?country=FR&kind=all
GET /provinces?country=Canada
```

```json
{
  "query": "coffee shop",
  "country": "US",
  "state": "California",
  "max_requests": 100,
  "enrichment": "full",
  "enrich_requests": 500
}
```

Send the object to `POST /search`. Use `"country":"all"` or `"scope":"world"`
for worldwide mode. Invalid country/region combinations return HTTP 400 before
Chrome is touched. The output includes `country`, `region` and the resolved scope;
the existing `province` field also carries region metadata for compatibility.

## Checkpoints, boundaries and verification

Global checkpoints include the canonical area, boundary hashes, pinned boundary
revision, query and discovery policy. Country/region aliases share a checkpoint.
A checkpoint for another country/region is rejected unless explicitly replaced
with `--fresh`. Iran commands retain their existing version-2 checkpoint identity
and original Iran polygons; global selections use version 3. Existing Neshan
commands continue to use the Iran-specific catalog.

The bundled data comes from Natural Earth's public-domain 1:10m country,
administrative-region, map-subunit and populated-place layers, pinned to revision
`ca96624a56bd078437bca8184e78163e5039ad19`. Geometry is simplified at 0.003 degrees
with topology preservation and coordinates rounded to six decimals. Polygon
holes and disjoint islands are retained; date-line components remain split.
Source SHA-256 digests accompany the packaged collections. The reproducible
builder is `scripts/build_global_geography.py`; Shapely is needed only to rebuild
the data, not to run searches.

The source uses approximate, dated, de facto boundaries. Coastline simplification
can exclude points near borders or water; regional and country masks are both
applied to global region selections. Territory classifications and available
regional levels follow the source catalog. See
[Natural Earth countries](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-0-countries/)
and [states/provinces](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-1-states-provinces/).

The automated suite verifies catalog identities, codes and aliases, region/country
validation, mainland and island geometry, date-line components, holes,
neighbour exclusion, world queue seeding/resume, HTTP catalogs and unchanged Iran
checkpoint identities. Google ranked search still has no authoritative total:
country/world coverage is best effort and `coverage.exhaustive` stays false.

Version 0.6 verification on 2026-10-08: **85 tests passed**, Ruff and dependency
checks passed, and all 4,653 regional geometries had valid bounds and closed
rings. The built wheel loaded the country/region catalogs and filtering without
Shapely installed. The attempted live US search returned the shared-browser busy
error because another Google Maps crawl held Chrome's lane. Global live checks
were deferred; the running crawl was not interrupted. Evidence is under
`var/acceptance/global/`.

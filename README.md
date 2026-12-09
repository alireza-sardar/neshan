<p align="center"><img src="docs/portfolio/cover.webp" width="920" alt="Street network with a travel route between two map pins"></p>

# Neshan · Maps & Tours

<p align="right"><a href="README.fa.md">نسخهٔ فارسی</a></p>

**End-to-end automation pipelines that turn scattered public web data into a searchable product.**

Neshan collects place data from Neshan and Google Maps and tour offers from seven Iranian travel agencies. It normalizes them into a validated catalog and serves the results in a Persian Telegram Mini App. The pipeline covers every stage: source reverse-engineering, resumable collection, raw archiving, normalization, quality gates, indexed search, authenticated serving and scheduled operation.

[Screens](#inside-the-app) · [Try the demo](#try-the-mini-app) · [Architecture](#end-to-end-pipeline) · [Engineering highlights](#engineering-highlights) · [Tech stack](#tech-stack) · [Operator guide](docs/OPERATOR_GUIDE.md)

| ~34k | ~12.5k | 624 | 7 | 30 | 70+ |
|:---:|:---:|:---:|:---:|:---:|:---:|
| lines of Python | lines of tests | Python tests + Node UI suites | agency providers | canonical specs | spec-driven changes shipped |

## Inside the app

Real Mini App screens. The place search uses demo data; tour prices are from when the screenshot was taken.

<p align="center">
  <a href="docs/portfolio/app-map-results.webp"><img src="docs/portfolio/app-map-results.webp" width="224" alt="Café search results with rating, distance, hours and a review"></a>
  <a href="docs/portfolio/app-tour-search.webp"><img src="docs/portfolio/app-tour-search.webp" width="224" alt="Tours screen with destination, origin, date and agency filters"></a>
  <a href="docs/portfolio/app-tour-options.webp"><img src="docs/portfolio/app-tour-options.webp" width="224" alt="Tour detail comparing dates, hotels and prices"></a>
</p>

## End-to-end pipeline

```mermaid
flowchart LR
    subgraph Acquire
        obs["Observe source<br/>Playwright over CDP"] --> col["Collect<br/>pooled aiohttp · bounded browser fallback"]
    end
    subgraph Persist
        col --> raw["Raw archives<br/>gzip · SQLite checkpoints"]
        raw --> norm["Normalize & validate<br/>Pydantic bundles · provenance"]
    end
    subgraph Serve
        norm --> cat["Catalog<br/>SQLite WAL · FTS5 · versioned projection"]
        cat --> api["aiohttp API<br/>HMAC-verified Telegram sessions"]
        api --> ui["Persian RTL Mini App"]
    end
    ops["systemd timer · tunnel supervisor · health checks"] -.-> col
    ops -.-> api
```

Each stage owns its data. Checkpoints, raw archives and the normalized catalog are stored separately. A failure in one agency or one stage does not corrupt the others, and every run can resume.

## Engineering highlights

**Source reverse-engineering and acquisition**
- Attaches Playwright to a persistent Chrome session over the Chrome DevTools Protocol. Inspects rendered DOM, pagination and network traffic to find the internal APIs each site uses.
- Uses those observed contracts for direct HTTP/API collection with pooled `aiohttp` connectors and semaphores. Browser automation is kept for the few operations that require it.
- Parses JSON APIs, JSON-LD, sitemaps, WordPress content and free-form Persian prose. Narrative day programs become deterministic, fixture-tested extraction rules instead of per-page LLM calls.

**Pipeline orchestration and reliability**
- A shared `BaseTravelCrawler` abstract class and provider registry define the stages `discover → collect → normalize → validate → persist` with typed crawl events. A new agency only implements source-specific logic.
- Every run has bounded concurrency, request budgets, timeouts and retries. Pacing persists across runs and honors `Retry-After`. Resumable SQLite checkpoints keep partial progress and report partial status.
- Adaptive geographic tiling over Natural Earth polygons covers 31 Iranian provinces and worldwide regions. Dense or truncated tiles are refined, and productive areas are visited first.

**Data modeling and quality**
- Pydantic models define a normalized tour bundle. Each offer is tied to its own dates, origin, ordered stops, transport, hotel, room, meal plan, price basis and currency.
- Each source is qualified against a written quality gate before a crawler is built. Source-specific classifiers publish an offer only with fresh positive evidence of availability. Sold-out, past and uncertain offers go to an evidence archive with reasons.
- SHA-256 content hashing over canonical JSON versions immutable bundles. Unknown facts stay unknown and are never inferred.

**Storage, search and ranking**
- SQLite in WAL mode with an FTS5 index and a versioned search projection. Projections can be rebuilt per agency, and a failed rebuild keeps the previous projection.
- Offer-level queries support facets, exact location and alias filters, cursor pagination and LRU caching. Benchmark scripts check search and option-page latency on large catalogs.
- Explainable place ranking combines rating priors, review volume, query relevance and distance. It uses only public facts.

**Serving and product**
- `aiohttp` web service with Telegram `initData` HMAC verification, background search jobs and a reader that does not open a source connection.
- Framework-free JavaScript frontend with Persian RTL layout, Jalali dates (`jdatetime`), locally served Vazirmatn fonts, responsive layouts and reduced-motion support.
- Telegram Bot API integration for the menu button and alerts. A supervised Cloudflare Quick Tunnel or Tailscale Funnel provides public HTTPS, with health checks and URL recovery.

**Operations and quality engineering**
- A hardened `systemd` service and timer refresh tours every six hours. Deployments check their own identity, and a public health endpoint reports status.
- 624 Python `unittest` cases on recorded source fixtures, Node `node:test` suites for UI logic, and Playwright UI checks for RTL, pickers, quotes and launch flows.
- Spec-driven development with OpenSpec: each feature, fix and migration has a proposal, design, spec delta, tasks and recorded verification before it is archived.

## Try the Mini App

Run this from the repository root with Python 3.10 or newer:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m scripts.serve_portfolio_demo
```

Open [http://localhost:8798](http://localhost:8798). The demo runs the real Persian interface with fictional places, dates, hotels and prices. It runs locally and needs no Telegram account, provider credentials or live catalog.

1. **Maps ·** Select Tehran, search for **کافه**, and switch from rating to distance. Open a card to see its hours and example review.
2. **Tours ·** Open **تورهای سفر**, pick **دبی** as the destination, and open the package to compare dates, hotels and prices. Return to the full list to see the guided-trip example.

## 1. Find and shortlist places

Search a category or a name, scope the area, then review addresses, ratings and opening hours where the source publishes them. In the Mini App, reopen results and sort by rating, review count or distance. Use the CLI or local API for reusable exports and broader geographic coverage.

```mermaid
flowchart LR
    query["What and where?"] --> sources["Neshan / Google Maps"]
    sources --> shortlist["Deduplicate and add public details"]
    shortlist --> results["Rank · review · export"]
```

```sh
.venv/bin/neshan-search 'داروخانه' --province Tehran --max-requests 100 > pharmacies.json
```

[Neshan setup](docs/OPERATOR_GUIDE.md#python-installation-and-verification) · [Google Maps usage](docs/GOOGLE_MAPS.md) · [Global coverage](docs/GLOBAL_GEOGRAPHY.md)

## 2. Compare trips across agencies

Filter by destination, origin, dates and agency. Open a package to see the choices tied to it, such as hotel, meal plan, room and flight when published. Guided trips show the meeting point and itinerary where available.

```mermaid
flowchart LR
    listings["Agency listings and departures"] --> check["Check dates and availability evidence"]
    check --> catalog["Link each offer to its own hotel and price"]
    catalog --> app["Search and compare in Telegram"]
```

Packages and guided trips share one search, with providers for Tahagasht, Dalahoo, Arand, Narvan, Alibaba and Eligasht, plus an archived Hipersia provider. Price basis stays visible and stale offers age out. Confirm prices and capacity with the agency before booking. [Tours search guide](docs/UNIFIED_TOURS_SEARCH.md) · [Agency quality gate](docs/AGENCY_SOURCE_QUALITY.md)

[Operator guide](docs/OPERATOR_GUIDE.md) · [Telegram Mini App](docs/TELEGRAM_MINIAPP.md) · [Project specs](openspec/README.md) · [Add another agency](docs/OPERATOR_GUIDE.md#add-another-agency)

## Tech stack

| Category | Technologies |
|---|---|
| **Language & runtime** | ![Python](https://img.shields.io/badge/Python_3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white) ![asyncio](https://img.shields.io/badge/asyncio-3776AB?style=for-the-badge&logo=python&logoColor=FFD43B) |
| **Browser automation & scraping** | ![Playwright](https://img.shields.io/badge/Playwright-2EAD33?style=for-the-badge&logo=playwright&logoColor=white) ![Chrome DevTools Protocol](https://img.shields.io/badge/Chrome_CDP-4285F4?style=for-the-badge&logo=googlechrome&logoColor=white) ![aiohttp](https://img.shields.io/badge/aiohttp-2C5BB4?style=for-the-badge&logo=aiohttp&logoColor=white) |
| **Data modeling & storage** | ![Pydantic](https://img.shields.io/badge/Pydantic-E92063?style=for-the-badge&logo=pydantic&logoColor=white) ![SQLite](https://img.shields.io/badge/SQLite_·_FTS5-003B57?style=for-the-badge&logo=sqlite&logoColor=white) ![GeoJSON](https://img.shields.io/badge/GeoJSON-1F6FEB?style=for-the-badge&logo=json&logoColor=white) |
| **Backend & API** | ![aiohttp](https://img.shields.io/badge/aiohttp_web-2C5BB4?style=for-the-badge&logo=aiohttp&logoColor=white) ![Telegram](https://img.shields.io/badge/Telegram_Bot_&_Mini_App-26A5E4?style=for-the-badge&logo=telegram&logoColor=white) |
| **Frontend** | ![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black) ![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white) ![CSS3](https://img.shields.io/badge/CSS3_RTL-1572B6?style=for-the-badge&logo=css&logoColor=white) |
| **DevOps & networking** | ![Linux](https://img.shields.io/badge/systemd-FCC624?style=for-the-badge&logo=linux&logoColor=black) ![Cloudflare](https://img.shields.io/badge/Cloudflare_Tunnel-F38020?style=for-the-badge&logo=cloudflare&logoColor=white) ![Tailscale](https://img.shields.io/badge/Tailscale_Funnel-242424?style=for-the-badge&logo=tailscale&logoColor=white) |
| **Testing & quality** | ![unittest](https://img.shields.io/badge/unittest-3776AB?style=for-the-badge&logo=python&logoColor=white) ![Node.js](https://img.shields.io/badge/node:test-5FA04E?style=for-the-badge&logo=nodedotjs&logoColor=white) ![Ruff](https://img.shields.io/badge/Ruff-D7FF64?style=for-the-badge&logo=ruff&logoColor=black) |
| **Process & docs** | ![OpenSpec](https://img.shields.io/badge/OpenSpec-spec--driven-6E40C9?style=for-the-badge) ![Mermaid](https://img.shields.io/badge/Mermaid-FF3670?style=for-the-badge&logo=mermaid&logoColor=white) ![Git](https://img.shields.io/badge/Git-F05032?style=for-the-badge&logo=git&logoColor=white) |

---

<p align="center">
  Designed and built by <b>Alireza Sardaripour</b>
</p>

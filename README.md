# Neshan · Maps & Tours

**Find places worth a visit. Compare trips worth taking.**

Neshan brings two kinds of scattered public information into one project. The Maps tools turn a place query into a reusable, ranked shortlist. The Tours system turns listings from different travel agencies into offers you can compare in a Persian Telegram Mini App.

[Try the Mini App](#try-the-mini-app) · [Explore Maps](#1-find-and-shortlist-places) · [Explore Tours](#2-compare-trips-across-agencies) · [Setup and operations](docs/OPERATOR_GUIDE.md)

## Try the Mini App

Run this from the repository root with Python 3.10 or newer:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m scripts.serve_portfolio_demo
```

Open [http://localhost:8798](http://localhost:8798). The demo runs the real Persian interface and uses fictional places, dates, hotels, and prices. It runs locally without a Telegram account, provider credentials, or a live catalog.

1. **Maps ·** Select Tehran, search for **کافه**, and switch from rating to distance. Open a card to see its hours and example review.
2. **Tours ·** Open **تورهای سفر**, pick **دبی** as the destination, and open the package to compare dates, hotels, and prices. Return to the full list to see the guided-trip example.

## 1. Find and shortlist places

Say you’re planning meetings in Tehran and want a café shortlist. Search a category or a name, scope the area, then review addresses, ratings, and opening hours where the source publishes them. In the Mini App, reopen your results and sort by rating, review count, or distance from the city center. Use the CLI or local API for reusable exports and broader geographic coverage.

```mermaid
flowchart LR
    query["What and where?"] --> sources["Neshan / Google Maps"]
    sources --> shortlist["Deduplicate and add public details"]
    shortlist --> results["Rank · review · export"]
```

The Mini App’s place search uses Google Maps. For a Neshan example, search for pharmacies in Tehran and save the results as JSON after setting up the Maps tools.

```sh
.venv/bin/neshan-search 'داروخانه' --province Tehran --max-requests 100 > pharmacies.json
```

[Neshan setup](docs/OPERATOR_GUIDE.md#python-installation-and-verification) · [Google Maps usage](docs/GOOGLE_MAPS.md)

## 2. Compare trips across agencies

Planning a four-night trip to Dubai from Tehran? Narrow the list by destination, origin, dates, and agency. Open a package to see the choices tied to it, such as hotel, meal plan, room, and flight when published. For a guided trip, see the meeting point and itinerary where available.

```mermaid
flowchart LR
    listings["Agency listings and departures"] --> check["Check dates and availability evidence"]
    check --> catalog["Link each offer to its own hotel and price"]
    catalog --> app["Search and compare in Telegram"]
```

The catalog supports packages and guided trips behind one search, with adapters for agencies including Tahagasht, Dalahoo, Arand, Narvan, Alibaba, and Eligasht. It keeps the price basis visible and ages out stale offers. Confirm prices and capacity with the agency before booking. [Tours search guide](docs/UNIFIED_TOURS_SEARCH.md)

## Built to run repeatedly

- **Maps work can resume.** Search and enrichment checkpoints preserve progress when work is interrupted or reaches a budget.
- **Agencies refresh independently.** A shared catalog connects each offer to its actual dates, transport, and price evidence.
- **The app serves saved results.** Map searches can be reopened. Tour browsing reads indexed catalog data instead of launching a crawl.

[Operator guide](docs/OPERATOR_GUIDE.md) · [Project specs](openspec/README.md)

### Add another agency

See the [agency onboarding guide](docs/OPERATOR_GUIDE.md#add-another-agency) for source qualification, crawler registration, and verification.

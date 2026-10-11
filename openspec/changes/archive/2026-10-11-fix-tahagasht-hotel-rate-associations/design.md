## Context

Known-profile CDP observation on October 11: phuket-pattaya-mahan-7night returns HTTP 200 and 14 `.hotelPrice .card[data-hotel-name]` price cards. Each card has ordered `.rightM` hotel rows (individual h6, city, star and meal labels), plus five shared traveler price rows. The first combines ROYAL PARADISE (PHUKET, 4 stars, BB) and CENTARA PATTAYA (PATTAYA, 4 stars, BB); adult double rate 246,690,000 toman. Cards two and three repeat DUANGJITT with different Pattaya hotels. Raw derived data captures one hotel per card, concatenated city/star/name attributes, and price hotel_name concatenation; normalizer name matching therefore fails. Multi-component price extraction also omits hotel context.

## Goals / Non-Goals

Preserve actual card combinations, individual hotel facts and shared prices without collapsing duplicate hotel alternatives or assigning category advertisements to hotels. Retain existing source price fidelity, unknown fields, freshness and shared domain/ABC contracts. No source booking/date search or changed live quote behavior.

## Decisions

Capture a stable ordinal within the page's price-card list on each recognized price component and hotel record. Store observed member records in derived hotel attributes JSON to avoid a schema migration; preserve exact city aliases for each member and leave missing individual meals unknown; derive members from rendered hotel row boundaries rather than splitting arbitrary names on commas. Both Python HTTP/offline and JS compatibility extractors implement equivalent semantics. Increment ENTITY_VERSION and provider normalizer version for replay.

Normalize each observed card into distinct hotel entities and one AccommodationOption with ordered StayItems; repeated names in different source cards remain independently bound. Preserve each hotel's own city/star/meal/image facts and available explicit nights. Do not guess nights from array position or translating a city. Associate detail rows through their source card ordinal; legacy unambiguous single hotel-name matching remains supported. Missing/ambiguous references remain unbound with flags. Existing table headings already accept several stays; adjust separators/context to readable arrows and include cities without claiming an inferred itinerary order.

Keep immutable raw page versions; incrementally re-extract archived affected detail entities and import updated bundles through shared checkpoint orchestration. Catalog database/WAL invalidation makes repaired data visible without service restart. UI asset changes are served from the checkout. Preserve separate raw archive/catalog/checkpoints and resumability. Use SQL to identify affected pages; no source-wide request scan.

## Resources and verification

Source observation: one owned CDP page under BrowserLane, reused sequentially for at most three representative detail templates; close only that page and detach. Public request comparison at most three HTML GETs, pooled with one connection, response/request limits from existing transport. Offline reprocessing uses one page at a time and incremental SQLite writes; no retained full archive list/DOM. Record request count/bytes, wall/CPU and reliable VmHWM; browser memory scope explicitly separate. Use isolated diagnostic records for source/CDP comparisons and meaningful fixture regressions for repeated/multiple hotels, mixed components, missing groups and single-hotel compatibility. Check app tables and RTL at mobile widths, then production catalog/API/UI after repair. No service restart or full/date inventory scan.

## Risks / Trade-offs

- Alternate hotel-row markup → compare observed templates, retain unknown/ambiguous provenance rather than guessing by comma/name.
- New grouping IDs → provider version/checkpoint replay and source evidence; shared product identity remains stable and old catalog history remains.
- Source card prices differ from dataset attributes → keep displayed values/original currency evidence; do not replace with unrounded data-price values.
- Data replay while scheduled refresh writes → derived table writes are isolated from page writer work; transactions and existing locks/checkpoint flow preserve integrity.

## Migration Plan

Implement/version extractors and normalization, verify in fixtures/diagnostic source captures, reprocess archived data and import through the provider. Verify the deployed saved-catalog view and record actual scope. Archive only after required checks pass. Immutable raw versions allow rollback/replay without deleting archive history.

## Open Questions

Resolved: source/CDP observation confirmed single-hotel theme1 and two/three-city theme2 layouts. Anonymous HTTP reproduces their published hotel/rate facts. Actual deployed API/UI and archived associations passed; see verification.md.

## Completed repair scope

The generic entity version replay initially included 1,129 non-tour derived records before interruption. The completed repair selected 312 pending tour detail pages explicitly, then used shared checkpoint normalization for 472 Tahagasht references. Both used existing immutable archive bytes and zero source requests. See verification.md for metrics, API/UI evidence and bounded source scope.

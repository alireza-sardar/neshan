## Context

The current v2 projection stores one safe row per owned offer. The Alibaba preview added an explicit cross-product family identity and a provisional detail response containing all choices for one date, but it still treats providers without family metadata as offer cards and renders choices as native selects. The owner requires a shared product card whose compact summary expands into the exact date × accommodation × transport × price relationships for dynamic packages and fixed tours alike.

The normalized catalog and source archives already preserve offer/departure/accommodation/price ownership. The presentation layer must query that ownership without creating giant bundles, loading every bundle JSON, merging stay lengths or converting currencies. The endpoint uses the existing Telegram authentication and CSRF rules. No source crawl, deployment or production catalog mutation is part of this change.

## Goals / Non-Goals

**Goals:**

- Present one card per fixed normalized product, or per explicit dynamic-package route + stay family.
- Aggregate only offer rows that survive the active search predicates; retain a representative owned offer for the card preview.
- Expose bounded contextual departure and accommodation axes, lazy matching offers, exact prices and source provenance.
- Support date-first and hotel-first exploration with the same agency-neutral component.
- Keep the relationship query fast, paginated and independent of full bundle deserialization except for the selected offer's final detail.
- Preserve simple-detail behavior while replacing interaction-time agency quotation in the Mini App with cached facts and source confirmation.

**Non-Goals:**

- Changing crawler source evidence, availability classification, normalized bundle ownership or the legacy authenticated quote API contract outside the Mini App.
- Combining different stay lengths, origins, destinations, currencies or unsupported alternatives.
- Inferring equivalence for products from different agencies or for dynamic products lacking explicit family metadata.

## Decisions

### Card identity

Projection stores `card_id`. For products with reviewed `card_family_id`, `card_id` is that source-owned family; Alibaba defines it as exact origin + destination + nights. Otherwise it is the normalized product ID, so fixed-tour offers become axes within their existing product. Cards never cross agency boundaries. Search filters are evaluated against a single offer before `agency_id + card_id` aggregation.

### Indexed option facts

Projection `offer-search-12` retains one row per eligible offer plus its card identity. Its safe JSON contains stable accommodation keys and display facts derived from the owned accommodation option, hotel stays, room/board labels, transport facts, public normalized traveler price lines, observation time and source link. The projection remains additive and rebuild-only when incompatible. It does not copy raw payloads, credentials or private identifiers.

Search card summaries aggregate from the complete filtered offer relation for each returned card: matched offer count, distinct departure count/range, distinct accommodation count/star range, and the cheapest comparable current price. The chosen preview row is the row that owns that minimum where possible. Foreign/mixed/quote-only prices remain separate and are never converted into the comparable minimum.

### Bounded options API

Add `POST /api/tours/v2/{tour_id}/options`, using the existing authenticated/CSRF v2 route family. The request accepts the selected offer/card, inherited search filters, direction (`date_first` or `hotel_first`), exact date, accommodation key, sort, cursor and limit capped at 20. It returns:

- the product/card identity and selected values;
- contextual date chips with counts and minimum comparable prices;
- contextual accommodation values with hotel/stars/area/board/room and minimum price;
- at most 20 matching owned offer summaries plus a version-bound cursor;
- total, truncation, catalog version and safe selected-offer detail link facts.

All relationship predicates run against one indexed offer. Date-first accommodation values come only from offers applicable to that date; hotel-first dates come only from that accommodation. Response JSON is capped by page size and a 256 KiB serialized ceiling. Invalid card membership, cursor/request mismatch and catalog change fail explicitly.

### Traveler-party prices

The options response returns a bounded `party_pricing` block for the selected date and accommodation. It is assembled only from current offers in the same card that own that exact date and accommodation. Public line facts are limited to source label, traveler category, age bounds, bed requirement, room occupancy, quantity constraints and known normalized currency components. The response also carries coherent departure capacity, price kind and observation time. Conflicting capacities become unknown rather than choosing one.

The browser calculates totals locally with decimal-string arithmetic: for each currency, it sums each selected traveler count multiplied by that line's unit component. IRR is formatted as toman only after summing; currencies remain separate and currency-rate endpoints are never used. The adult row with the lowest stable component ordering provides the source start-price display. At least one adult is required, and known departure capacity caps the sum of all traveler counts.

A line carrying `quantity_constraints.fixed_count` describes a fixed-party source search and disables extrapolation. The UI explains the published party size and links to the agency for another composition. The calculator appears for any agency whose normalized offers publish coherent per-traveler lines; no agency identifier or source label parser exists in the runtime UI.

### Periodic refresh is the interaction boundary

Every fact used after the Tours screen opens—departures, hotels, rooms, boards, transport/flight facts, traveler price rows, capacity, availability and observation time—comes from a normalized bundle saved by the bounded periodic crawler and copied into the versioned projection. Search, detail, option-axis requests and passenger arithmetic query only that local catalog/projection. They never invoke a provider, browser, agency HTTP client, currency service or live-quote engine.

The Mini App no longer renders or submits the legacy live-quote form in either v1 or unified Tours. That authenticated backend contract may remain for compatibility outside this UI, but it is not part of the Mini App interaction path. Detail instead shows the cached observation age and a public agency source link with wording that asks the user to confirm price and capacity there. A missing cached relationship stays unknown or unsupported until a later periodic refresh; an interaction never fills the gap by calling the source.

### Shared progressive UI

Cards show compact range/count chips and matched-choice count. Detail loads option axes after opening and renders a horizontally scrollable Jalali date strip. Accommodation rows are sorted and paginated 20 at a time, with name/stars/board controls. A reverse-path toggle changes only query direction. A single-value axis renders as a fact.

Changing date keeps the accommodation only when the next response reports it as compatible; otherwise the UI clears it and announces the reason. Selecting an offer renders its exact cached transport, room/board, price components, observation time and source CTA. The sticky bottom bar reflects only that selected offer. Product, date, accommodation and direction are stored in the hash while the dialog is open and removed when it closes.

The mobile detail dialog owns the viewport while open: background scrolling is locked, every child may shrink below its intrinsic content width, long mixed-direction values wrap inside the sheet, and the dialog never exceeds the viewport width or height. Card summaries use separate date and accommodation chips. Date ranges omit the year only when both endpoints are in the current Jalali year; star ranges ignore unrated/zero-star stays and name their presence separately. A matched-option count appears only when an active search predicate narrowed that card.

Visual verification captures the entire browser viewport while a detail sheet is open. It does not use an element screenshot for tall calculator or option content because element bounds can exceed the viewport and create a misleading offset/crop. At both 320 and 390 pixels, in both themes, the checker requires the root document scroll width to equal its client width while the calculator is populated.

Board codes are display metadata rather than user copy. The shared formatter maps `RO`, `BB`, `HB`, `FB`, `AI` and `UAI` to Persian labels and keeps raw codes in provenance. Zero or unknown stars are omitted. Transport sections render only when at least one direction, operator, service number or departure time is present. The sticky selection bar has a fixed-width CTA and a two-line price block that can shrink and wrap without widening the dialog.

Month tabs render the Persian year as plain digits without grouping and omit it for the current Jalali year. Date-axis aggregates carry the selected representative offer's complete safe display price in addition to the comparable IRR minimum. The client uses a compact `از …` label for an evidenced amount, including indicative fixed-party prices, and uses `نیاز به استعلام` only when the representative has no displayable amount. The option browser itself never becomes a vertical scroll container; the dialog is the single vertical scroll owner, while month and date strips retain intentional horizontal scrolling.

### Performance and compatibility

Projection `offer-search-14` adds two rebuild-only read models beside the evidence rows:

- `offer_search_cards` contains one row per agency + card with its representative result, precomputed unfiltered date/hotel/stars/price/count summary and freshness bounds. The common no-filter search path ranks and pages this small table instead of grouping every evidence row.
- `offer_search_options` denormalizes each offer × current departure relationship with the card, accommodation, price, availability and date keys needed by the option browser. `offer_search_option_dates` and `offer_search_option_axes` precompute the contextual date and accommodation groups, including their representative minimum-price row. Composite card/date/accommodation/sort indexes page a selected card without scanning or sorting the whole family in Python.

Filtered search still proves a match against one complete offer row. It selects matching card keys first, joins their precomputed representative/summary facts where the filter does not narrow an axis, and computes only the filtered aggregates that can actually change. Contextual facets retain their existing meaning and fair agency ranking remains intact. The materialized tables are rebuilt transactionally once after the periodic agency imports. Incremental product writes mark the snapshot dirty; readers then use the authoritative offer-row path until the bounded refresh publishes a complete replacement, so they never use partially updated summaries.

The performance acceptance workload is a private synthetic or read-only-derived catalog with at least 100,000 projected offers and one Istanbul family comparable to the Eligasht (~36,000 rows) and Alibaba families. Warm and cold representative searches must finish below 1 second, and a 20-row date-first or hotel-first option page on the largest card must finish below 300 ms. Measurements report catalog rows, card size, payload bytes, wall time, CPU and peak RSS. Accommodation facts remain materialized to avoid bundle reads, page size stays 20 and serialized responses stay under 256 KiB. The old detail fields remain during migration so existing callers continue to work.

## Risks / Trade-offs

- **Large cards can still have tens of thousands of offers** → query the indexed option table, paginate in SQL, cap response size, and measure both a ~36,000-row Istanbul card and the complete 100,000-offer catalog.
- **A product may contain choices that are not truly alternatives** → fixed tours use their existing product identity; cross-product grouping remains opt-in through source-owned family metadata and never crosses stay length.
- **The cheapest comparable row can hide mixed-currency choices** → show the comparable “from” amount only when eligible and preserve every selected offer's original currency parts.
- **Hash state can become stale after refresh** → validate selected values against the current options response and clear only incompatible selections.
- **Projection migration temporarily blocks v2** → bump the projection version, rebuild the private preview explicitly, and require the same rebuild before rollout. Rollback restores the earlier code and projection version/rebuild while Alibaba remains default-off.

## Migration Plan

1. Land writer, reader, API and frontend together with projection `offer-search-14`.
2. Rebuild only the private preview catalog and validate integrity.
3. Run focused/baseline tests and attached-CDP preview checks.
4. Keep both OpenSpec changes active and stop before merge/deployment.

## Open Questions

None for preview. Future providers must declare dynamic family identity only after source relationship review; fixed products require no provider-specific frontend work.

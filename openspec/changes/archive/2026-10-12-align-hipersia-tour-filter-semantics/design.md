## Context

The Mini App loads only Tahagasht and gates all views on fresh positive eligibility. Its exact locations differ from the internal catalog's substring search. Hotel/meal/transport/date/price constraints operate on associated offers; price comparison additionally requires adult double-room per-person single-currency components. Twelve saved Hipersia v3 bundles have no qualified current offers and unlabeled traveler/room prices. Some owned departure IDs have unknown scope and all transports are unbound.

## Goals / Non-Goals

Audit all filters and details; fix evidence-backed Hipersia mapping; preserve raw relationships, uncertainty and Tahagasht contracts. No enablement, UI changes, full crawl, source inventory inference or deployment. Distinct origins remain alternatives with per-offer ownership; the existing app's product-level origin matching limitation is documented for future enablement, not changed here.

## Decisions

- Normalize owned explicit member meal codes/descriptions by `text_key` into BB/HB/FB/AI/UAI/UI/RO. Keep unrecognized labels in the description and raw evidence, with the filter code unknown. Never borrow global breakfast.
- Build source-group transport choices from that group's unambiguous primary/local labels and existing enum vocabulary. Bind only through the price row's authored owner or explicit reference. Generic vehicle descriptions remain unknown; transport segments do not create itinerary stops.
- Retain a source-group duration variant and unique origin on its owned rate. Mark owned fixed exact departures specified; windows/on-request/yearless schedules stay unknown for exact-date matching. Recognize two slash-format dates separated by تا as a window; retain other multi-date expressions as ambiguous rather than taking the first date. Alternative vehicle labels remain unknown rather than taking the first mode. No global fallback attaches dates or transport to unrelated cards/tables.
- In a multi-authored product, a duration stated in only some groups is not a common product duration. Keep it on owned variants and leave the global scalar unknown; otherwise the existing service's product fallback could wrongly admit another group's offer. Complete associated stay totals remain supported.
- Keep unlabeled adult/room prices uncomparable; preserve IRR/toman factor and decimal strings. Validate Hipersia grouped fractional amounts locally and remove grouping before shared decimal parsing; the existing shared parser otherwise rejects `1,234.50`. Leave Tahagasht parsing unchanged. No guessed aliases, airport-to-city assignments, nights derived from days, hotel-rate joins or current status.
- Reserve `listing_checked_at` and `current_listing_urls` for qualifying current audits. This provider has none: leave those fields absent and retain native publication time/URLs separately in source-backed `extra_attributes.publication_listing`. This prevents a publication timestamp from implying a qualified freshness check in details.
- Version normalization for offline reimport. Replay a private copied archive into a separate diagnostic catalog, one bundle at a time, with no HTTP/client. Measure monotonic elapsed, process CPU and `/proc/self/status` VmHWM; exclude Chrome. Capture immutable-row checksums before/after.
- Bounded live check: acquire BrowserLane, attach existing Chrome, one owned page, two representative Hipersia details with >=0.8s pacing and whitelisted document/XHR/fetch traffic metadata. Inspect actual local app assets using an isolated test identity/catalog; optionally inject saved public detail responses solely for rendering diagnostics, explicitly bypassing neither production loading nor eligibility in code. Preserve existing tabs; no credentials or customer database access. A busy lane leaves required checks and archive pending.

## Risks / Trade-offs

Missing source availability, traveler/room labels and accommodation bindings mean full filter congruence cannot be claimed. Some source hotels have facts but no associated price. Product-wide origin matching cannot discriminate two owned rate alternatives; enablement must address that separately. Source group changes require versioned reprocessing; capture IDs and provenance remain intact. Browser evidence covers a bounded sample, not inventory or all source templates.

## Migration Plan

Only diagnostic offline reimport in this order. A later approved onboarding must add a positive freshness classifier, agency-aware loading/meta/requests, coherent origin handling and unsupported-feature reporting, validated specs/tests, then an explicit deployment with paced refresh scheduling. Existing normalization versions/history remain preserved; no deployed data is changed.

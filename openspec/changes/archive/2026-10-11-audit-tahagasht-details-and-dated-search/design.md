## Context

296 catalog products link to individual pages; archive discovery may contain additional or retired pages. Existing extraction covers published detail/card facts; dated searches are separate observations.

## Goals / Non-Goals

Goals: audit all discovered individual URLs using the attached browser, compare dates/rates/components, trace each distinct search template, and establish anonymous HTTP feasibility with selected dates and party parameters.

Non-goals: booking/payment, speculative combinations, automatic combinatorial date searches, changing app eligibility based on a sample query.

## Decisions

Use one owned CDP tab and the shared BrowserLane. Inventory is the union of catalog, archive and live supported sitemap discoveries. Respect robots and pace visits. Stream one compact JSONL observation per page; read projections rather than all bundle JSON. Compare independent DOM counts/content with existing parser and saved projections; separate changes since prior observation from parser omissions. Network evidence retains public paths and selected semantic fields only, never credentials, headers, session keys or opaque result identifiers. Investigate static JavaScript and read-only searches; poll sequentially within limits. Reports state date/party/template coverage and source failures. Update artifacts before any parser/data repair.

## Risks / Trade-offs

Source/network changes or gone pages → retain status and retry recoverable failures once. Date selection can yield empty inventory → do not interpret as all-date unavailability. Shared browser memory → one tab, sequential visits, compact output and per-response processing. No production migration initially; removing audit helper/report rolls back maintenance without changing stored data.

## Confirmed detail currency repair

Some `.priceItemToman` blocks contain an amount and `icon-toman` but no unit paragraph. Read explicit icon/text currency with conflict handling; do not infer currency from a CSS wrapper name. Preserve original source text, zero and missing values. Increment entity extraction and normalizer versions; reextract affected existing archives and normalize affected bundles under writer isolation, retaining raw captures/history and observed dates. Source changes discovered by the audit require separate fresh captures before replacing old monetary facts. Include parser regressions and projection comparisons before migration.

## Confirmed program/hotel repair

The publisher reuses `.pi-content` inside `#tourHotels` and `#tourPlans`. Restrict hotel introductions to the hotel section; retain plan blocks separately in `tour_itinerary_days`, ordered by source position. Map those blocks to the existing `TourProduct.itinerary` and field evidence. Do not infer itinerary cities/day dates/hotel bindings from prose. The existing app already renders product itinerary as an RTL ordered program. Retain the original titles and descriptions; headings must not be duplicated in body text. This additive archive table requires provider compatibility when absent and versioned re-extraction. Refresh all audited changed public facts using new sanitized captures before updating projections, preserving raw history.

## Observed search transport and completion

Actual detail pages publish advertisements; dated controls live on category cards. The source opens a result popup, so the dated audit uses one owned anonymous context with at most a source tab and its owned result tab, on the existing CDP browser. Earlier native calendar selection was observed; final cases set explicit DOM inputs consumed by the source and verify wire dates. Only search and room expansion are exercised. Transient hotel context is retained in memory for anonymous replay and redacted on disk. API result shapes/counts and at most three samples per list are retained, with an 8 MB retention ceiling (not a browser-buffer allocation limit).

Both combined synchronous search and subsequent room requests work using anonymous HTTP for the three tested configurations. Source hotel/airline filters and fallback status must be respected by any future quote feature. That feature is outside this change and remains unsupported by the production provider. One date pair/party across three templates cannot prove global inventory or endpoint stability.

Fresh public captures were made for 12 changed URLs. Archive writes acquired the writer lock and reused the page writer without its frontier-reset constructor or enqueue behavior. Entity repair streamed individual bodies; 312 tour-root archives were classified and 133 affected products reprojected with checkpoints. A row-object checksum serialization error in verification was corrected; the already applied extraction was rechecked and projections completed offline. HTML captures and bundle history remain preserved. Actual source text and independent DOM counts were compared, and the current Vietnam catalog projection was rendered in the existing app UI using an isolated fixture.

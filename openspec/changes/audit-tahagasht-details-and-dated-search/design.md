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

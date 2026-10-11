## Context

The current catalog's Kusadasi example contains ten hotel-bound detail offers with six traveler rate rows each and three unbound category advertisements. Existing foreign-key chains are intact; an audit found no orphan hotel references. The UI already receives accommodation IDs and original row labels, but gives too little context and repeats raw advertisement strings under interpreted tables. Hotel descriptions often contain the entire source rate row, mixing Latin names/codes and numeric prices into Persian text.

## Goals / Non-Goals

**Goals:** Correct mixed-direction source text throughout dynamic app lists/descriptions; price panels whose hotel, meal/night context and traveler/room basis are apparent; directly inspectable database associations.

**Non-Goals:** Guess missing hotel/room types, alter source amounts or availability, convert currencies, reimport archives, change pricing calculations or restart user jobs.

## Decisions

- Extend the shared safe text renderer to split Latin phrases and numeric expressions into `bdi dir=ltr` runs. Preserve every source character and logical order; build text nodes, never parse source HTML. Skip elements which already explicitly manage direction (`bdi`, options) and keep block/list direction RTL with start-aligned native markers. Apply the helper to dynamic tour texts and shared Maps descriptions/lists, with controls preserved.
- Hotel price offers get explicit hotel headings using the established isolated name/star helper, ordered stay details (meal/nights) and structured row explanations (occupancy, extra/with/without bed, age and charge basis). Unknown attributes remain unknown; original labels survive in expandable source text. Clearly label unbound advertisements as having no specified hotel/room. Use source confirmation notices and keep partial/mixed components separate.
- Add `offer_rate_context` as an additive SQLite view over current offers, price lines, accommodation stays and hotels. One row per offer/rate/stay, retaining stay ordinal; unbound ads get null hotel columns and an explicit association status. Expose decimal component arrays and source labels rather than inventing one total. No normalized payload/history/source mutation is necessary.
- Catalog initialization creates the view for new imports. Install just the view DDL into the deployed DB in one short transaction and verify it against existing projections; no full import or cached service restart. Track the applied view definition and hash unchanged product/offer/price projections around the DDL.

## Risks / Trade-offs

- A text tokenizer cannot interpret arbitrary typography → isolate common Latin phrases/numeric expressions, preserve source text and test parentheses, dates, prices, units, lists and hostile literal markup.
- Multiple hotel stays can multiply database view rows → retain stay ordinal and document one rate/stay row rather than summing across stays.
- Some missing rates have meaningful source traveler labels → only label explicitly unpriced rows as requiring a quote; wholly missing/filler rows remain omitted.
- SQL view changes are not source corrections → report that existing associations were valid and publish an auditable projection, not fabricated hotel mappings.

## Migration Plan

Create artifacts, implement static text/price rendering and additive view, verify isolated DB/UI tests and real saved mappings, install the view without rewriting data, check deployed asset bytes/PID, document usage and normal archive/strict canonical validation. Rollback static files and drop the added view; source data remains untouched. Native Telegram client layout is not independently tested.

## Open Questions

None block this scoped correction.

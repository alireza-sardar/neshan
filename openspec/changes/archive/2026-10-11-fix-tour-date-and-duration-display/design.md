## Context

See proposal.md for motivation. `tours.js` renders every variant's duration in the general trip section. Kusadasi's saved six-night/seven-day trip has ten unnamed hotel variants with identical durations, so a valid shared fact becomes repeated text. Variant/offer associations remain useful and must not be deleted.

Date normalization already records original calendar/text, precision, year, value status and conversion method. A `derived` value can mean a calendar conversion, a season/month-window boundary, or `start + stated nights` for an estimated return. The current UI maps all three to one vague label.

## Goals / Non-Goals

**Goals:** Explain the recorded derivation honestly and deduplicate general summary facts while retaining genuinely different/named variants, route ordering and hotel/rate choices. Verify the actual saved example and browser rendering.

**Non-Goals:** Change dates, availability classification, price logic, filter semantics, stored catalog IDs, hotel choices or the crawler. Do not confirm flight return times from night arithmetic.

## Decisions

### Presentation-only date provenance

Choose labels from `conversion_method`, with context for window boundaries and estimates: Jalali conversion, boundary of the published window (not an exact departure), and estimated return based on nights (flight time unconfirmed). Show unique original source schedule texts near the dates. Preserve unknown/yearless text; generic derived facts with no recognized method get a cautious source-derived label, not a calendar-conversion claim. A normalized model migration would duplicate provenance already available and needlessly reimport data.

### Distinct variant summary facts

Normalize Persian/Arabic digits, whitespace and Persian letter variants for comparison. Skip unnamed variant durations equal to the main duration; deduplicate remaining name/duration labels while retaining named options and distinct durations. Keep all variant IDs, offer associations, accommodation details and prices unchanged. Removing model variants would lose valid hotel/rate relationships.

### Isolated UI verification and static publication

Use a dedicated local app with signed test identity, compact fixtures for date mechanisms and representative saved Kusadasi records. Assert summaries, labels, preserved choices, original source text, mobile width and console errors. Separately check stored explicit Jalali conversions and night arithmetic with source fields. Static assets are served from disk with revalidation, so verify the running service serves the new file without restarting or disturbing user jobs. Extend project tour documentation and retain verification evidence.

## Risks / Trade-offs

- Derivation method strings evolve → unknown methods retain cautious labeling; do not guess confirmed dates.
- Aggressive deduplication could hide distinct variants → deduplicate displayed name/duration facts only, preserve named/different options and every model association.
- Stored calendar conversions can be correct while source schedules become stale → retain source/freshness and confirmation notices; validation does not establish flight inventory.

## Migration Plan

Implement the static rendering changes, run targeted browser/normalization checks, document findings and verify the running app asset checksum. No service restart or data migration. Rollback restores the previous static asset. Archive only after required checks pass.

## Open Questions

None block this scoped fix.

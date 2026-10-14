## Context

The two Dalahoo tests normalize 2026-10-12 captured fixtures against their observation time, persist the bundles, then use `TourQueryService.search_tours` without controlling its separate query clock. The service intentionally excludes departures before its current UTC date. On 2026-10-14, two October 13 fixtures are filtered out, reducing expected totals from four to two and from three to two.

## Goals / Non-Goals

**Goal:** Make the relationship and exact-location assertions stable on any calendar day while retaining an assertion that past departures are excluded.

**Non-Goals:** Change the service's production clock, freshness window, catalog records, crawler parsing, fixture dates or eligibility decisions.

## Decisions

1. In the two tests, patch the `datetime` dependency imported by `travel_crawlers.service` with a wrapper around the real `datetime` class and set only `now()` to 2026-10-12 12:00 UTC, the fixtures' capture day. Other datetime methods retain their real behavior. This injects the clock at the consumer boundary without adding a runtime API or altering global time.
2. Keep the default current-only query and existing totals/location/relationship assertions. Advance the injected clock to 2026-10-14 in one test and assert the expired October 13 departures disappear. Do not use `include_expired=True` as a shortcut for the original checks.
3. Use the complete unchanged `tour-query-pricing` historical-inspection requirement as the preservation delta required by installed OpenSpec 1.4.1. No behavioral contract changes.

## Risks / Trade-offs

The patched service clock is local to each `with` block, so parallel tests and production calls retain their own time. A fixture departure on the chosen capture day remains future under the existing day-granular filter. There is no new crawler request, CDP operation, database migration, data refresh or service restart.

## Verification

Reproduce the two failures first; run both focused test modules and the isolated full suite after the change. Strictly validate the preservation delta, archive normally and validate canonical specs. Record actual results and skipped checks.

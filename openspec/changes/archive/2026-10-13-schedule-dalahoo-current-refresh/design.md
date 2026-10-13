## Context

The six-hour `neshan-tour-refresh.timer` runs `scripts/refresh_telegram_tours.py`, which previously invoked Tahagasht and enabled Arand only. Dalahoo `normalize.fresh()` requires listing and detail timestamps no older than 86,400 seconds. The source archive initially had 137 primary-listed candidates and a complete cached sitemap inventory on 2026-10-13; the one authorized refresh observed 120 primary-listed candidates. Another 800 sitemap-only trip IDs are historical discovery candidates, not positive current membership. The live catalog's Dalahoo count had fallen to 22 before this refresh. The prior Dalahoo CDP audit establishes the three primary listing families and anonymous HTTP path. This order forbids Chrome use, so no new browser behavior is inferred here.

## Goals / Non-Goals

**Goals:** Refresh all current primary-listed Dalahoo candidates every six hours under explicit work limits, preserve independent agency results, and restore current offers with one bounded production run.

**Non-Goals:** Requalify the historical sitemap-only cohort on each timer tick, change source parsing/eligibility semantics, rebuild the full catalog, or restart a service.

## Decisions

1. Add a Dalahoo `--listed-only` crawl scope to the existing CLI/provider/store. It still checks all three source listing families and uses the existing sitemap inventory TTL; only detail selection is restricted to IDs with fresh primary listing membership. This avoids spending the recurring detail budget on roughly 800 sitemap-only historical candidates. `--listed-only` applies only to live `crawl`, not archive normalization or the explicit full qualification command.
2. The timer invokes enabled Dalahoo after the existing Tahagasht and Arand steps, independently. It uses `crawl --listed-only --max-tours 180 --max-requests 200 --seconds 1200 --delay 0.8`. With the fresh 120 listed IDs, the tour budget has 60 slots of headroom. The worst planned request mix for 180 listed details is three listing pages + robots + seven sitemap maps when the 24-hour sitemap TTL expires + 180 detail GETs = **191**, below the 200 request cap. Normal runs reuse cached details younger than 24 hours and usually cached sitemap maps, so actual requests should be lower. Collection remains one active detail request, a two-connection pool and at least 0.8 seconds between request starts. The first 120-candidate run used 101 GETs and 549.22 seconds; extrapolating its average request latency to 180 details would exceed the original 600-second plan. The provider's allowed maximum of 1,200 seconds gives measured headroom without increasing traffic. A six-hour timer yields at most four runs per day: **800 admitted requests/day**, **4,800 seconds/day** operation time, and at most 720 listed-detail admissions/day under these hard limits. These are caps, not expected traffic or a site-wide completeness claim.
3. Treat `budget_exhausted`, `resource_budget_exhausted`, failed candidate events and failed discovery as nonzero CLI outcomes in `--listed-only` mode. The timer reports `source_failed` for Dalahoo but still runs the other agencies. This prevents a successful exit when only the first 180 of a growing cohort were checked. Fresh listing timestamps enter each normalized bundle even when a still-valid detail capture is reused; the shared checkpoint hash then updates the catalog without forcing unnecessary detail requests.
4. Keep the timer unit unchanged: its next invocation reads the edited script directly, so no service restart is required. The one authorized production refresh uses the Dalahoo CLI on the existing archive/catalog after checking Maps jobs and refresh lock; capture before/after v2 counts and CLI metrics. Do not run the entire three-agency script solely to repair Dalahoo now.

## Risks / Trade-offs

- **Listing cohort exceeds 180 or the source slows:** the bounded step reports failure and stale offers age out; increase budgets only after measured demand and source pacing review. The Dalahoo provider's source discovery hard cap is 500 IDs.
- **One or more detail fetches fail:** successful offers persist; the run reports partial failure, and the failed candidate remains diagnosable/resumable. Never claim a complete refresh from a zero exit on partial work.
- **Six-hour timer is delayed by Maps jobs:** defer according to the existing lock/job rule; source evidence can still expire. Report the next timer activation and any skipped run.

## Migration Plan

Run focused and baseline tests, strict OpenSpec validation, then one bounded Dalahoo production crawl without Chrome or service restart. Verify catalog count and source metrics, archive/validate the change, and commit only changed paths. Rollback is the prior script/CLI code; catalog freshness continues to expire conservatively if refresh stops.

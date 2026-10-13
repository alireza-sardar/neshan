## Context

Main currently serves Tahagasht and Dalahoo from `offer-search-4`; the reviewed Arand branch contains the generic v2 hotel/rate renderer and `offer-search-6`, but its agency is preview gated and production has zero Arand bundles. Arand current evidence expires after 24 hours. The approved source audit used attached operator Chrome; production collection can use its verified anonymous HTTP path without using Chrome or private form values.

## Goals / Non-Goals

**Goals:** Publish Arand's qualified offers with their group-owned hotels and room rates, preserve v1 and existing agencies, refresh source evidence every six hours, and retain a reversible deployment record.

**Non-Goals:** Guarantee inventory, calculate a combined USD/IRR payable price, add Arand live quote, or expand the unreviewed source scope.

## Decisions

1. Merge the reviewed branch with its writer and reader together. Keep the isolated preview flag for existing local runs and add `ARAND_TOURS_ENABLED=1` for production. Set the same nonsecret enablement in service and refresh unit drop-ins; do not read or edit the protected bot environment file.
2. Extend `scripts/refresh_telegram_tours.py` with an Arand branch gated by the registry. Run Tahagasht and Arand independently after the Maps-job check, record each status, and exit nonzero on a partial failure. The Arand command uses the default `var/arand/archive.sqlite3`, at most 150 listed details, 180 HTTP requests, 360 seconds, 0.8-second pacing, and the provider's two-connection limit. It reuses fresh archived details and checkpoints. Do not run a browser in the timer.
3. Create the production Arand archive from a fresh bounded source crawl, not by promoting private preview data. Copy the live catalog with SQLite backup into a private deployment staging path. Crawl into the staged catalog, then explicitly rebuild `offer-search-6`. Check saved bundle counts, offer-group associations, 9203's 5-star and ECO prices, agency states, eligibility, baseline tests, and an in-process v2 smoke test before installation.
4. Keep a timestamped SQLite backup of the original live catalog. Quiesce only the tour-refresh writer with its lock, checkpoint and atomically replace the staged DB file, then run the existing guarded `scripts/deploy_telegram_tours.py` (it waits for active Maps jobs). Verify the restarted service and isolated v2 reader. Rollback restores the backup catalog and prior Git revision/enablement if post-deploy health fails. No operator Chrome or Tailscale unit restart.

## Risks / Trade-offs

- Source availability or markup changes during recapture → bounded run fails closed; no live catalog replacement.
- Reader/index mismatch during installation → keep replacement and guarded restart close together; v1 stays available and v2 emits `projection_rebuild_needed` until the matching reader starts.
- A timer collides with catalog replacement → hold the existing refresh lock during the swap; stage uses a separate DB.
- Production authenticated Mini App routes cannot be tested with fabricated credentials → use existing public health plus isolated fixture-auth v2 checks and report this limit.
- Fresh current counts may differ from the preview → report source-time counts and reasons, without forcing old offers current.

## Migration Plan

1. Merge branch, implement gate/refresh and tests, validate and commit code.
2. Stage and recapture bounded Arand data; build and verify `offer-search-6` offline.
3. Configure nonsecret user-service gates, save rollback catalog, install stage, guarded restart, smoke check.
4. On failure, disable Arand, restore prior reader/catalog from the recorded commit and backup, and rerun the guarded restart; keep source archive for diagnosis.

## Open Questions

None; current source response and live eligible counts remain deployment-time observations.

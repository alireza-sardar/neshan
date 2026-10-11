## Context

The active service runs this checkout, started before commit 6e06935. Archives and the catalog already exist locally; no transfer is needed. Preflight shows zero queued/running Maps jobs, healthy worker/bot and active tunnel/refresh timer.

## Goals / Non-Goals

Goals: activate the reviewed runtime and verify public access, authentication, current catalog, a real quote and service resource health. No new extraction or inventory guarantees; no browser/tunnel restart, credential publication or customer data inspection.

## Decisions

Use the existing idle-job deployment script; it checks queued/running jobs before restarting only neshan-telegram. Preserve deployment-operations contracts through unchanged deltas. Reuse the existing signed deployment-test identity authentication helper inside diagnostics without emitting credentials/session material. Verify one supported online package with explicit future dates and two adults; at most one quote attempt (two source POSTs), existing engine concurrency/pacing/size/time bounds. Store only sanitized health facts in private diagnostic files and workflow evidence. No production full crawl or new browser investigation is needed: this is rollout of the already observed implementation.

## Risks / Trade-offs

- Source inventory changes → report unavailable/partial honestly; service health alone does not establish inventory.
- Service restart brief interruption → require no active jobs; retain tunnel and browser.
- Existing catalog could age out → verify freshness and schedule; refresh only if evidence requires it.
- Rollout failures → retain archives and additive schema; restore reviewed prior tracked runtime from 13dd240 and restart after the idle gate, without resetting unrelated work. Capture failures before rollback.

## Migration Plan

Check prior verification and compile/import readiness, then restart through scripts/deploy_telegram_tours.py. Check local and public endpoints and protected quote route. Attach Playwright to the existing loopback CDP session under BrowserLane for a production form render at 320/390/1280 widths, using one owned anonymous context and no source quote submission; close only that context. Confirm service remains active and restart count stable; record observed memory/CPU rather than promises. Correct refresh documentation from Chrome to HTTP. Validate and archive the completed rollout.

## Open Questions

None; deployment explicitly authorized.

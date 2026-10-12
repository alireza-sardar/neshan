## Context

A scoped operator Chrome/CDP observation of Dalahoo trip 33675 on 2026-10-12 found a daily `<p>` with a narrative text node, an icon-only `<span><i class="fa fa-bed"></i></span>`, then a text node beginning `= اتوبوس`. The page was a single successful HTML document request in the observed navigation; no itinerary XHR/fetch appeared. `Node.text()` collapses descendants and whitespace, so current `detail()` saves a single `... . = اتوبوس` string. Normalization copies that string to the itinerary description. The existing generic detail CSS uses `white-space: pre-line`, so newline-separated descriptions render as separate lines already. A read-only saved-catalog scan found the literal ` = ` in 690/2,107 Dalahoo itinerary days across 212/909 bundles (62/204 days in 25/109 current tours), and 0/544 Tahagasht days across 472 bundles. These are stored-data counts, not a source-wide claim.

## Goals / Non-Goals

**Goals:** Preserve meaningful Dalahoo day fragments and order for display; retain original text for evidence and semantic review; make future captures normalize to readable v2 descriptions; document existing-data repair.

**Non-Goals:** No new tour facts, route interpretation, price or availability changes, schema migration, shared-catalog mutation, deployment or service restart in this change.

## Decisions

1. Add bounded display lines to each extracted Dalahoo `.dish` part while leaving `part.text` and `program.text` unchanged. The latter are consumed by reviewed narrative hashes, so changing them would invalidate unrelated route qualification. Split at source block boundaries (`p`, `br`, direct `.comma` children and detail spans); inside a paragraph, walk nested text/icon nodes in source order and split only at an icon followed by a text node beginning decorative `=`. This also covers source markup that nests both icon and label in one span. Keep all words and order. Literal prose equals signs remain.
2. Join display lines with newlines in `ItineraryItem.description`, which already accepts text and is serialized to v2 `itinerary_days`. Keep raw source text and selectors in source evidence. The independent source-fidelity verifier compares live flattened program text to this raw evidence, then checks normalized display text separately. Older captures without display lines use their original text unchanged; do not try to repair them by global string replacement.
3. Keep the HTTP collector and one bounded HTML parse per fetched detail. Existing 60-day/20-dish/MAX_TEXT limits apply; display lines add only bounded data from those same nodes, with per-line clipping and no browser runtime requirement. The CDP visit is investigative only. Increment extraction and normalization versions so refreshed captures are identifiable.
4. No projection schema/version bump: search facts do not contain itinerary descriptions. A refreshed normalized bundle is needed for v2 detail to return repaired text. Deploy instructions include a bounded Dalahoo recapture, re-normalization and projection consistency check/rebuild command if the catalog import does not update it automatically.

## Risks / Trade-offs

- Old parsed archives have flattened text but no DOM structure → retain honest old descriptions until a source recapture; do not infer boundaries from ` = ` alone.
- Unexpected markup may include other icon patterns → preserve source text on unrecognized structures, verify fixtures/live examples and monitor.
- More retained display lines increase archived payload → cap output by the existing per-dish text bound and day/dish limits; test representative sizes.

## Migration Plan

No shared catalog writes in this work order. For deployment, use one bounded Dalahoo `crawl --force-refresh` invocation with repeated current detail URLs, avoiding repeated all-seed discovery; that command recaptures and normalizes into the catalog. Resume only pending IDs with later bounded runs. Verify sampled persisted itinerary descriptions and run the offline search projection rebuild/check only if incremental projection is stale. Do not treat `normalize --force-normalize` alone on old parsed captures as repair. Rollback uses the previous code/catalog snapshot; preserve archive history. Record the exact commands and sequencing in the Dalahoo runbook after verifying CLI flags.

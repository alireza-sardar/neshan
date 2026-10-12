## Context

Hipersia is absent from the Mini App but still appears in the shared registry, so `travel-crawl hipersia` and `travel-catalog import hipersia` remain available. The owner has retired the source. A read-only inspection of the active `var/travel-catalog/catalog.sqlite3` found zero Hipersia agencies, products, checkpoints, crawl runs and quotes; no catalog data migration is needed. Private diagnostic archives and historical code contain the twelve collected tours and must remain intact. A separate Dalahoo investigation is active and outside this change.

## Goals / Non-Goals

Goals: make Hipersia unavailable through normal agency and catalog entrypoints; reject direct Hipersia crawl/import attempts without opening a network client or writer; keep read-only archive inspection and historical evidence; document the retired state.

Non-goals: delete source code, tests, raw evidence, immutable OpenSpec history, or private archives; change Tahagasht, the Mini App or deployments; perform new source observation or a collection benchmark.

## Decisions

- Remove Hipersia's adapter from `AGENCIES`. Registry creation is the common gate for shared CLI, catalog import and provider quotation. Keep the historical adapter and `HipersiaCrawler` implementation in place for offline audit/revival, outside the active registry.
- Keep direct `status` and `verify` commands read-only. Make the direct `crawl` entrypoint reject before constructing a client or opening an archive; make direct `normalize_main` reject before forwarding to catalog import. This avoids leaving a working back door while preserving archive inspection.
- Keep all ignored `var/hipersia*` evidence in place. The active shared catalog has zero Hipersia rows, so no destructive deletion or data migration is justified. If another catalog contains Hipersia records, it remains historical and is not silently rewritten by this source retirement.
- Change integration tests to instantiate the retained historical provider directly and add explicit retired-registry/command assertions. Existing extraction and normalization regression tests continue to protect the archive's interpretation.
- Explain reactivation as a future owner decision with its own OpenSpec change, fresh known-profile CDP audit, source/availability congruence and explicit registry/catalog/app enablement.

## Risks / Trade-offs

- Direct imports of the retained low-level collector still permit manual developer use. Normal command paths are disabled; historical modules are kept for evidence and tests.
- A separately deployed process may still run old code until deployment is explicitly authorized; this change performs no service restart.

## Migration Plan

No data migration. Verify the active catalog remains free of Hipersia rows, test the shared command gate and direct command rejection, then archive the OpenSpec change. Rollback would restore the registry and direct commands in a new reviewed change.

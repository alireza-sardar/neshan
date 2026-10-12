## Context

The registry already imports lightweight agency adapters. V2 duplicates the two slugs and Persian names in projection and reader code, and the benchmark names them again. This change concerns the shared integration path, not source crawling; no agency website observation or CDP access is needed.

## Goals / Non-Goals

**Goals:** One lightweight metadata directory, dynamically validated agency filters, enabled-only reads without deleting disabled rows, per-agency refresh and failure isolation, stable existing output when the registry has its present two entries.

**Non-Goals:** UI edits, new source collection, changing published offer facts or quote provider semantics, shared-catalog writes.

## Decisions

- Append `name_fa`, `tours_enabled`, `search_adapter` and `display_order` to frozen `AgencySpec`, preserving old crawler constructors. `registry.tours_agencies()` evaluates the registry each call so a test-only entry or feature toggle is reflected without module reload. Sort by display order and slug.
- Only enabled specs with an adapter participate. Import the adapter on projection/manifest use, never when importing the registry. Search/detail display names are read from the current registration even if an indexed payload predates a reviewed name change. Keep existing agency-specific source interpretation in its package. A new provider supplies its own `search_facts.py`; no default facts are invented.
- `SearchFilters.agency_ids` becomes bounded strings with a runtime validator against enabled slugs. A bad/disabled id raises a Pydantic validation error that HTTP exposes as 422. `_base` always restricts to enabled slugs, then applies the requested subset; disabled stored rows remain intact.
- Preserve `offer-search-4` because no stored field changes. Include enabled-set identity in the catalog cursor/cache version when it differs from projected agency identities, so toggling a registry entry invalidates paging while the existing two-provider catalog keeps its prior version hash. Checkpoint/freshness transitions consider enabled agencies only.
- Rebuild agencies independently, retaining other rows on failure. A registered agency with zero indexed rows reports `unavailable`; indexed but zero current rows reports `empty` or `stale` as appropriate. Meta still includes enabled agencies and their declared capabilities.
- Benchmark cases and coverage are generated from enabled registry entries, with representative generic filters. It opens the shared catalog read-only and writes only optional separate output.

## Risks / Trade-offs

- A registry toggle can change cache/facet visibility without a catalog write → bind cache and cursor version to enabled-set identity.
- An invalid adapter path can break one projection refresh → catch per-agency errors, record failure and continue, but never silently advertise unsupported capabilities.
- Existing Tahagasht quote plumbing remains source-specific → onboarding may set `live_quote` true only after a separate generic quote integration; the registry path supports ordinary Tours agencies without shared edits.

## Migration Plan

Ship reader and writer together. No projection rebuild for current `offer-search-4` facts. Test a private catalog for synthetic agency writes; use the shared catalog only for read-only benchmark. Rollback is code-only because the schema and fact payload stay unchanged.

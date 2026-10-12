## Decisions
Use the same known Persian names already exposed by v2 meta for search/detail agency blocks. Keep this two-agency mapping shared in the projection module; never rewrite the source bundle name. Bump projection VERSION to require explicit offline backfill for existing rows. V1/quote/prices/ranking/freshness remain unchanged. This is backend presentation metadata, not a crawler extraction change; the preceding scoped source observations remain applicable.

## Verification and migration
Regression asserts Persian names on search, detail and meta. Rebuild the real catalog, rerun focused/baseline checks and latency/memory benchmark with no source requests. Retain sanitized example and resource output in this change. Normal validated archive/explicit-path commit; no deployment or restart. Existing resource bounds are preserved.

## Context

The v2 reader first applies eligibility and selected-destination evidence, then sorts the resulting offer rows. On the shared catalog read-only at 2026-10-17 10:03 UTC, `place:ist` had 342 stored rows, including 87 with `price_irr`; all 87 priced rows had `qualified=0` and `checked=NULL`. The current-result query had 255 rows, zero with `price_irr`, in either match mode. The reported null-first page therefore does not demonstrate a sort inversion in this catalog. Publishing those historical rows would violate the current-offer contract.

## Goals / Non-Goals

**Goals:** Make the known-price-first invariant unmistakable in the price sort SQL and contract; test it using eligible mixed-price offers and archived priced rows. Preserve full-match-before-relaxed tiers and the separate departure/duration meanings.

**Non-Goals:** Reclassifying Tahagasht offers, refreshing source evidence, fabricating prices, changing the API payload, or changing the projection schema.

## Decisions

1. Continue filtering with `_select` before ordering. The destination predicate requires positive place evidence, and `qualified`, `checked` and validity gates stay in `_base`.
2. Keep the active-filter unknown-count tier first. Within a tier, use an explicit `CASE WHEN price_irr IS NULL THEN 1 ELSE 0 END` key, followed by decimal ascending or descending amount and stable `result_id`. This is equivalent to the existing SQLite `price_irr IS NULL` expression but makes the null-last requirement reviewable. Do not add a price predicate merely because a price sort was requested; an unpriced result remains visible after priced results.
3. Keep `departure` and `duration` sort expressions unchanged. Do not bump `RANKING_VERSION` or `offer-search-8`: eligible output order is equivalent and the stored facts do not change. An old cursor remains valid for the same request/catalog version.
4. Build source-shaped catalog fixtures with multiple current Istanbul-equivalent destination matches: two known IRR bases, one `quote_required` unpriced offer, and one historical priced offer. Assert both price directions, strict/relaxed modes, cursor order, and departure/duration order. Use the existing shared `place:dxb` fixture destination to avoid dependence on production contents.

## Risks / Trade-offs

- A price-sort test cannot make currently unqualified Istanbul rates bookable. The controller must separately investigate source evidence if those 87 rates are expected to be current.
- The live authenticated service may be reading a different catalog snapshot. The read-only database counts and any live API observations must be reported separately.

## Migration Plan

No migration, projection rebuild or service restart is performed in this order. The controller can deploy the code with its normal guarded process. Rollback is the prior SQL expression, which has equivalent ordering for eligible rows.

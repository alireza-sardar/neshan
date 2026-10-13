## Context

The v2 API sends `price.kind`, optional `original`, `components[]`, `additional_costs[]`, and completeness. Arand's mixed IRR/USD starting fare is correctly non-comparable and has no single `original`; the existing generic `money()` uses `original` only, so the card and detail say inquiry despite known base parts.

## Goals / Non-Goals

**Goals:** Generic readable multi-currency amounts and separate known mandatory extras on cards and detail, preserving RTL and partial-price meaning.

**Non-goals:** Currency conversion, payable total calculation, backend price changes, agency-specific UI, booking or live quote.

## Decisions

1. Extend the pure `unified-tours-core.js` money formatter: `original` remains preferred; otherwise format valid `components[]` independently and join with a visible plus. Accept only nonnegative decimal strings in the reviewed IRR/USD/EUR currencies. Use Persian digits, toman for IRR and Persian currency names. Keep `quote_required` as inquiry.
2. Add a pure known-extra formatter for mandatory `additional_costs` with supported amounts/currencies and source type labels (visa, airfare/flight, generic cost). Render under the base, not in its total. No HTML from source text. Cards and details render separate `<bdi dir="rtl">` price components in a wrapping RTL flex row; plain-text select labels use Unicode bidi isolates.
3. Cards and details use the same helpers. A partial base keeps «از»/«قیمت تقریبی» and an explicit confirmation note. An absent usable amount stays inquiry. Offer choice grouping uses the formatted facts, so materially different components remain distinct.
4. Add formatter/unit and preview browser checks at 390 px light/dark. This is generic UI behavior under a separate OpenSpec change, in the same isolated worktree. No deployed service or shared catalog changes.

## Risks / Trade-offs

- **Mixed amount mistaken for final cost:** Keep `from` and separate extras/confirmation wording.
- **Bad source payload:** Reject malformed amounts and omit separators; never interpolate HTML.
- **Narrow cards:** Allow line wrapping within the existing price panel and verify phone screenshots.

## Migration Plan

No data migration. The generic asset change remains in the preview branch pending review; later deployment would publish it with the matching v2 backend and normal guarded UI checks.

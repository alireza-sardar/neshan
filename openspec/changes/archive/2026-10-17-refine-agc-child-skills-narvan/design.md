## Context

The Narvan source audit found a page calendar whose numeric month setting meant different Persian months on two detail pages; the visible event, page-owned widget settings and daily narrative had to be read together. The later Tours rollout used distinct registration-channel and cart offers and verified its first scheduled refresh after deployment. These observations are recorded in `docs/NARVAN_CRAWLER.md` and the archived `publish-narvan-unified-tours` verification. Existing child skills already cover positive booking evidence, offline normalization, semantic review, registry integration and bounded refresh, so this change fills only the remaining decision gaps.

## Goals / Non-Goals

**Goals:** Make source-calendar interpretation and refresh handoff explicit in `$agc-init`; make independent date/availability semantics, distinct-booking preview, parked UI browser work and first scheduled-refresh evidence explicit in `$agc-front`.

**Non-Goals:** Change a source parser, availability rule, schema, API response, UI renderer, timer configuration or production catalog. Do not turn Narvan's selectors or month numbering into assumptions for another agency.

## Decisions

- For event calendars, inspect the event-bearing day and its page-owned settings and compare with authored schedule text. Treat inactive/passed/adjacent CSS as display state requiring interpretation, not standalone booking evidence; do not derive departure from the viewport month or page update timestamp. This is a general source-evidence check, not a hard-coded Elementor mapping.
- At crawler completion, provide the reviewed cohort and freshness interval plus the precise seed/detail/cache/budget assumptions needed for a bounded refresh. `$agc-front` remains responsible for app integration and an authorized deploy; broad discovery stays separate.
- In Tours, `date.kind=fixed` may coexist with `availability.status=on_request` when only capacity needs confirmation. Preview each distinct supported booking method without following a booking/payment action.
- On an authorized publication, verify the first scheduled refresh from its independent per-agency outcome and a fresh eligible count/freshness/warnings read. Attribute controller-supplied observations separately from checks run by the implementing agent. This verifies one run, not future reliability.
- Apply the parent's parked-window rule to the UI's owned CDP context while keeping the emulated phone viewport independent of OS window bounds.

## Risks / Trade-offs

- More skill text can obscure existing guidance → add short instructions at the relevant stage, with no source-specific selector or fixed budget.
- Calendar widgets vary → require cross-checking owned evidence rather than prescribing one month-number convention.
- Post-publication checks require authorization and a timer run → describe the handoff and report pending evidence when publication is outside scope; do not trigger a crawl or restart for a skill edit.

## Migration Plan

No runtime migration. Validate both skills and their links, archive the unchanged preservation delta through the installed workflow, then commit only the skill and archived change files.

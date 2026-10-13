## Context

Arand's source has a primary hotel-and-rate group, optional alternate group tables, traveler-specific amounts, and separately described airfare and visa costs. Its initial extraction and preview exposed how a correct page parse can lose ownership or price meaning before display. The archived `preserve-arand-hotel-rate-options`, `preview-arand-unified-tours`, and `deploy-arand-unified-tours` verification files record the observed cases. This change updates guidance only.

## Decisions

1. Extend `$agc-init` at its existing DOM, semantic-review and checkpoint steps. Require a source-owned option/rate/stay matrix, explicit distinction between price components and total comparability, and selective source recapture only when retained raw evidence lacks the fact. Keep Arand selectors and observed amounts as an example link, never a default for another provider.
2. Extend `$agc-front` at its adapter, common-UI verification and handoff steps. Trace every distinct source option through normalized bundle, projection, search/detail and selected UI view. Preserve unsupported/unknown facts rather than assigning placeholder hotels or costs. A preview is not production evidence; production activation must stage a fresh qualifying catalog and matching reader, verify unaffected agencies and provide rollback.
3. Deployment authorization follows the current work order and prior owner approval. The skill's handoff must not require a new controller approval when deployment is already authorized. A preview-only direction remains in force until changed.
4. Preserve canonical `agency-framework` and `deployment-operations` requirements unchanged. Their full preservation deltas satisfy installed OpenSpec 1.4.1 for a documentation-only change.

## Verification and limitations

Validate both skills' frontmatter and relative links, then apply their new checks as a read-only dry run to the dated Arand evidence. Strictly validate and archive OpenSpec, then verify canonical specs. No new CDP observation, crawler run, catalog rebuild or service operation is needed for these instruction edits. Counts in archived verification are dated examples, not current inventory targets.

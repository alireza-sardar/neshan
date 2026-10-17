## Context

Narvan's qualification repair established the source-backed rules now documented in the canonical agency/audit contracts and the focused `$agc-init` and `$agc-front` skills. The parent `$agc` entrypoint still leaves several cross-cutting decisions easy to miss when debugging an existing provider or handing it to app integration.

## Goals / Non-Goals

**Goals:** Add short, generalizable reminders and links for offline normalization, phrase-scoped narrative review, charge-basis evidence, safe attached-CDP windows and post-publication refresh verification.

**Non-Goals:** Change runtime behavior, qualification thresholds, source-specific selectors, child skills, Narvan data, services or catalogs.

## Decisions

- Edit only the parent skill at the relevant workflow stages. Link to the focused child procedures instead of copying Narvan-specific parsing or numeric budgets.
- An offline command means zero HTTP/browser requests even under force flags. Missing raw facts become `recapture_required`; a separate selected-URL collection has explicit bounds. This reflects the existing crawler-audits contract and Narvan regression.
- Phrase-owned departure/route claims remain usable after unrelated prose changes; review genuine conflicts rather than block a whole template. The current agency-framework narrative requirement already establishes this.
- Treat commerce unit evidence and unknown charge basis separately: person capacity plus per-unit quantity semantics can establish per-person pricing, while an unlabelled price stays indicative and noncomparable. Avoid asserting a universal WooCommerce rule.
- A short-lived offer cohort needs a recurring bounded refresh prepared before publication and a first scheduled-run check afterward. The detailed app/deploy procedure stays in `$agc-front`.
- Any Chrome window opened over the shared CDP lane is parked immediately at the lower-left using the existing helper or equivalent window bounds. This minimizes interference with operator work and does not change the test viewport.

## Risks / Trade-offs

- Extra entrypoint text could duplicate child skills → keep each addition to a short decision rule and link the detailed procedure.
- An example could be mistaken for universal qualification → state evidence criteria and unknown outcomes without source-specific numeric thresholds.
- A documentation-only change cannot prove crawler compliance → validate links and skill format; report that no live source or runtime check was performed.

## Migration Plan

No runtime migration or deployment. Validated archive synchronizes the unchanged preservation delta, then the skill edit is committed.

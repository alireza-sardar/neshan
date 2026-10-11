## Context

Live CDP observations show ten hotel cards with five prices each and a shared under-two policy; all sixty normalized hotel rate rows are correct. The same package is advertised on three category pages with `شروع قیمت از` and `icon-toman`, without a hotel name. Text-only price capture loses the semantic currency icon.

## Goals / Non-Goals

**Goals:** Preserve evidenced listing units and labels, make each category occurrence inspectable, and repair the audited saved product coherently.

**Non-Goals:** Infer a hotel from the lowest amount, merge independent occurrences, infer traveler charge basis, certify booking inventory, refresh unrelated tours or rewrite raw historical captures.

## Decisions

- Share category-price DOM extraction between rendered category cards and general page extraction. Capture the original display, label, amount and explicit unit with evidence (`icon-toman` or published unit text); do not insert currency into original display text. Absent/conflicting units remain unknown.
- Normalization uses captured units before text fallback, retains original labels in offer attributes, and sets `from` only for known starting-price components. Keep traveler basis unknown and advertisements unbound. Increment normalizer version for changed interpretation.
- Use existing public offer fields: category advertisements have their actual category `booking_url`, and `pricing_conditions` explicitly retains the category title and original price labels. Private `extra_attributes` additionally retain structured label/evidence fields. UI identifies category advertisements, shows those pricing facts and the `from` prefix, and links to the category URL. Independent repetitions remain separately inspectable. This avoids a domain-schema change and lets the running service consume corrected bundles through its existing cache invalidation without restart.
- Re-extract audited card unit evidence from saved public HTML where available, comparing original labels/amounts with live CDP captures. Rebuild only the Kusadasi product through the normal provider and catalog save transaction; preserve original source observation timestamps, price amounts, eligibility and hotel entities. Keep prior immutable bundle versions and raw captures. Avoid loading other bundles.

## Risks / Trade-offs

- Currency icons can change → recognize only the observed explicit icon; test absent/conflicting/zero cases and retain evidence.
- Repeated ads can appear as separate inventory → explicit category context and starting-price labels; no hotel assignment or party total.
- Historical re-extraction can imply new freshness → keep original observation times; document live audit separately.
- Targeted save rebuilds current source projections → retained immutable bundle history and unchanged raw archive, with before/after hashes of unrelated products and hotel/rate values.

## Migration Plan

Create artifacts, implement extraction/normalization/UI, verify fixtures and attached-CDP source output, perform bounded one-product re-normalization with audit evidence, verify cache invalidation and served static assets without restart, record results and normal synchronized archive. Roll back code and restore the previous product bundle from immutable history if necessary.

## Open Questions

None block the scoped correction. Published prices remain indicative and require agency confirmation.

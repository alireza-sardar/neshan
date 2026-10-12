## Context

Dalahoo refresh already iterates type 1, 2 and 3, stages membership only after all succeed, and deduplicates dated trip IDs while retaining listing URLs. Existing `cdp-semantics-final.json` and the source audit document all three listings. The previous expansion qualified type 2 and two foreign examples only.

## Goals / Non-Goals

Require implementers to discover the website's primary listing seeds themselves, including when the owner supplies only a detail URL. Preserve existing runtime and dated evidence; this documentation change does not collect or qualify the remaining type 1/3 details.

## Decisions

- Add a concise agc-init seed discovery step before template qualification. Inspect homepage/navigation, categories, filters, pagination and relevant observed requests using required CDP investigation; sitemaps can help find candidates but cannot prove current membership.
- Record sanitized seed URL, source label/scope, discovery provenance, observation timestamp, membership source, pagination/termination, duplicates and included/excluded/pending coverage in source evidence/design. Follow published links rather than guessing query values.
- Require explicit accounting for omitted listing families and bounded/failed discovery. Separate listing discovery from detail review, normalization and current-offer qualification.
- Link the shared quality checklist and Dalahoo's explicit three-seed table, reusing prior evidence. No duplicate new browser run or resource measurement for documentation-only maintenance.

## Risks / Trade-offs

Navigation and counts change over time: dated captures remain historical evidence; future runtime changes still require fresh CDP checks. Homepage discovery must be bounded to requested scope and public source URLs. No claim of universal site coverage or inventory follows from finding these three seeds.

## Verification

Validate skill metadata, manually review the new workflow against Dalahoo's existing seed loop and dated CDP/source audit, run existing Dalahoo provider/source-audit regressions, validate change strictly, archive normally and validate canonical specs. No new wording-matching tests, deployment, database change or restart.

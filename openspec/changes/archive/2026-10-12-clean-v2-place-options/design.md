## Context

`core/search_places.json` retains 487 place identities, including 17 provinces whose Natural Earth fallback `name_fa` is Latin. These IDs are useful as internal ancestors but must not become Persian UI labels. The current saved eligible projection has 20 same-name province/city candidate pairs and 16 pairs with identical destination offer sets. Its stored version is `offer-search-3` while this checkout expects `offer-search-4`; this change must not rebuild that shared catalog.

## Goals / Non-Goals

**Goals:** Keep `/places` and destination facets Persian and free of equivalent same-name region choices; preserve exact filtering and coherent counts.

**Non-Goals:** Translate unreviewed provinces, change source/place resolution, alter indexed offer facts, rebuild the shared catalog, or change the frontend.

## Decisions

- A v2 place option is publishable only if `name_fa` contains Persian/Arabic script and no Latin letters. Names with no reviewed Persian label remain in the registry for exact aliases, ancestors and existing filter IDs. No automatic transliteration or English fallback is used.
- A candidate duplicate is a province and city in the same country whose normalized Persian names or nonempty English names are equal. Suppress the province only when their sets of **currently eligible destination offer IDs** are identical. This uses the unfiltered eligible universe so contextual facets and `/places` make the same stable choice; filtering cannot split an equal set. Equal empty sets count as duplicates, leaving the city as the zero-count option. Different sets preserve both choices. Origin-only membership does not affect destination deduplication.
- Read the candidate memberships from the indexed `offer_search_values`/`offer_search` tables under the existing eligibility predicate. Candidate pairs are bounded by the reviewed registry; cache the small candidate-pair topology in code and use a single bounded query per response, retaining only memberships for those pairs. Do not load bundles or call upstream services.
- Apply the same visibility set before constructing `/places` items and the `destinations` facet universe. Preserve unreviewed/duplicate IDs in input validation and SQL predicates for old clients. Other facets and result facts remain unchanged.
- `search_projection.VERSION` remains `offer-search-4`: no stored fact, place resolution rule or index interpretation changes. The v2 reader imports the writer's version in the same commit, and incompatible stored projections still return typed 503. A later source-backed name or resolution change would require a version bump and explicit rebuild.

## Risks / Trade-offs

- Hiding an unreviewed province removes its picker choice until a Persian label is reviewed; its existing ID still works for direct requests. The country/city alternatives stay visible.
- A province and city can cease to be equivalent when new offers arrive; the next request recomputes eligible sets and both choices reappear. Time-bound eligibility is applied consistently with existing v2 reads.
- This is a reader/data-presentation correction, not an agency crawler change. No website DOM or Chrome/CDP source observation is needed; the saved projection and registry are the evidence. The shared catalog is opened read-only for audit only.

## Migration Plan

No schema migration or shared-catalog rebuild. Release the reader code with its current `offer-search-4` writer version, then run the existing guarded v2 smoke checks after the controller handles the previously pending version-4 rebuild. Rollback is a code revert; no stored facts change.

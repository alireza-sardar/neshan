## Context

The seed discovery contract covers primary listings but does not yet mandate a full sitemap graph. Dalahoo's prior source audit explored one index and six children, with 800 trip URLs including old departures and services. This historical discovery is separate from current membership and detail qualification.

## Goals / Non-Goals

Require complete exploration of the discovered agency sitemap graph and fallback from missing/default sitemap to robots declarations. Preserve bounded resources, source scope and truthful coverage. This maintenance updates guidance only, not a runtime collector or an all-detail crawl.

## Decisions

- Check default `/sitemap.xml` and inspect `/robots.txt` for every `Sitemap:` declaration. Robots declarations also supplement an existing default, preventing missed additional roots. Missing, soft-error or invalid default XML triggers declared-root fallback. No sitemap means explicitly unavailable discovery evidence, not an empty agency.
- Traverse all reachable public source-owned index children and URL sets, including published compressed maps with bounded decoding. Deduplicate maps/URLs and detect cycles; count raw records and unique candidates by family. Validate scope and redirects before requests; foreign-host declarations need verified source ownership and an explicit scope decision.
- Reconcile sitemap tour candidates with primary listings, preserving sitemap-only and listing-only provenance. Existing fresh-positive availability gates remain authoritative; missing from a sitemap cannot delete an independently qualifying offer, and sitemap entries/lastmod cannot establish availability.
- Use pooled HTTP, pacing, bounded requests/bytes/decoded XML and a persisted/batched frontier. Budget cutoffs/failures leave unresolved child maps pending with resumable checkpoints. Declare the graph fully explored only after all reachable in-scope maps are accounted for; this proves sitemap coverage only, not that the publisher indexed every page or that every detail is qualified.
- Link the quality guidance from both agc-init and agc; clarify Dalahoo's existing historical sitemap evidence without refreshing counts.

## Verification and limits

Validate both skills, manually compare the complete modified requirement with canonical retained scenarios, check guidance against the dated Dalahoo sitemap audit and run existing shared sitemap regressions. Strict change validation, normal archive and canonical validation complete the work. No new source observation, crawl, resource benchmark, baseline run, deployment or database mutation is required for documentation-only policy maintenance. Future runtime implementations must verify fallback/index/duplicates/cycles/limits/failure cases against actual source behavior.

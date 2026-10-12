## Context
The shared origin test runs against product alternatives before offer filtering. Mini App price filtering already uses the selected offers, but their origin ownership is ignored. Detail returns all current choices and catalog search returns every departure. Initial read-only validation found 472 saved / 205 current Tahagasht bundles and no multi-origin current product.

## Goals / Non-Goals
Implement agency-neutral ownership filtering and consistent price/schedule/origin views. Preserve exact Mini App matching and existing catalog matcher, API field shapes, availability gates, pricing math and live quote explicit request semantics. No provider extraction, deployment, schema migration or worker_2 files are changed.

## Decisions
- Shared `offer_origins` resolves an offer's identified Location (nonempty name/city/code/alias/language name), otherwise product alternatives. Country-only/empty Locations are not origin identities. No variant, connecting-flight or country inference.
- `_offer_matches` accepts the consumer's existing location matcher (catalog default, exact Mini App override). Remove the earlier product-origin gate so owned origins missing in product metadata can match.
- Effective origin lists use stable deduplication; fallback alternatives can remain when no filter is active, while an active origin limits displayed alternatives to exactly matched locations.
- Shared applicable-departures helper retains specified IDs and explicit all-departure scope; unknown applicability cannot borrow unrelated dates. Use selected offers in search; detail origin-prunes offers and referenced variants/accommodations/transports/hotels/departures while other filters still identify matching choices separately. With no origin, keep existing detail choices.
- Facets derive origins from current eligible offers; no new cache or upstream requests. Runtime work remains linear in cached offers/departures with small per-product sets.
- Verification uses separate regression module, isolated authenticated app and one owned CDP context/page at phone width, plus bounded public Tahagasht DOM origin observation. Retain only public source facts and screenshots, no cookies/auth/private data. Acquire shared BrowserLane, use 30-second timeouts and close only owned resources.
- Audit projection reads one row at a time without raw source history; record Python elapsed/CPU/peak memory separately from shared Chrome. No production crawl benchmark is claimed.

## Risks / Trade-offs
Unknown ownership retains product fallback by explicit contract; this is not evidence of a single exact departure origin. Catalog substring matching remains compatible; Mini App retains exact matching. Required CDP check unavailable/busy means pending work and active change.

## Migration Plan
No data migration. Controller may publish the code with the pending quote fix using the established deployment script; this order performs no deployment/restart. Rollback is reverting this commit.

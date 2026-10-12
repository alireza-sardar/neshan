## Why

Primary listing seeds alone can miss tour pages indexed elsewhere. The owner requires complete agency sitemap exploration, including robots.txt discovery when the default sitemap is absent, as a mandatory onboarding strategy.

## What Changes

- Require checking `/sitemap.xml` and robots.txt Sitemap declarations, traversing all discovered sitemap indexes and child maps, classifying their URL families and reconciling tour candidates with primary listings.
- Require bounded resumable exploration with explicit complete/partial/unavailable scope, deduplication and provenance; sitemap presence alone never establishes current offers.
- Update agc-init, shared agc/quality guidance and Dalahoo documentation, reusing dated sitemap evidence.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agency-framework`: extend primary seed discovery to require complete sitemap exploration and robots fallback.

## Impact

Documentation/process only. Existing collectors, current-offer classifiers, storage and deployed app remain unchanged. This order does not crawl historical detail pages or assert that every sitemap URL is available. Runtime work under this guidance needs its own evidenced implementation and checks.

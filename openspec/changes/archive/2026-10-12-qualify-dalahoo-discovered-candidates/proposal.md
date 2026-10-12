## Why
Sitemap discovery currently leaves hundreds of Dalahoo detail candidates unexamined. The owner requires a resumable examination of each discovered tour page, explicit current/rejected/pending decisions, and relationship-preserving normalized database writes for approved offers.

## What Changes
- Persist dated, versioned per-candidate qualification decisions separately from discovery and catalog history.
- Add a bounded qualification command that progresses through the combined sitemap/listing frontier without repeatedly selecting already examined pages.
- Interpret newly observed current narratives into tested source-owned route/stay rules; preserve source failures and unreviewed facts as pending, not unavailable.
- Execute and reconcile the complete discovered candidate cohort in bounded runs; compare representative persisted facts with operator CDP.
- Clarify the skill's post-discovery examination and database acceptance step.

## Capabilities
### New Capabilities
None.
### Modified Capabilities
- `dalahoo-archive`: per-candidate examination, durable decisions, truthful cohort completion and normalized qualified persistence.

## Impact
Dalahoo provider/archive/CLI, source review annotations, focused tests, skill and documentation. Shared ABC orchestration, exact locations, positive listing gate, source price semantics, separate archives/catalog and unsupported live quotes remain preserved. No deployment, service restart or booking submission.

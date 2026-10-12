## Why

Hipersia's China page shows that useful itinerary, hotel and transport facts can be embedded in prose while exact departure, bookable status and comparable price are absent. Future agency crawlers need an evidence-based source quality gate and a reliable way to extract narrative facts without fabricating missing fields.

## What Changes

- Define mandatory pre-implementation source qualification against the Tours product/filter requirements, with an explicit accept, restrict-scope or decline decision for representative active templates.
- Require agency-specific, fresh positive current-offer evidence and explicit stale/unavailable rejection at discovery, normalization and app admission, preserving historical archive evidence.
- Extend relationship guidance to narrative HTML: developer analysis of section text, bullet lists and daily programs; deterministic source-scoped extraction, provenance, conflict handling and regression fixtures.
- Put the rules in root agent instructions, `$agc` / `$agc-init`, the workflow and a reusable agency quality checklist. Existing Hipersia retirement and Tahagasht behavior remain unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agency-framework`: require source qualification and prose-aware relationship extraction during onboarding.
- `tour-current-availability`: require source-specific, positive and fresh current-offer classification for new providers, with historical/unavailable records excluded from current publication.

## Impact

Policy/spec/skill documentation only. No crawler, schema, application, database, service or deployment changes; no new live crawl. The ongoing Dalahoo source audit is separate and remains untouched.

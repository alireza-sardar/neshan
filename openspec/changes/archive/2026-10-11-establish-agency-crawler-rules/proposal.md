## Why

The owner requires permanent instructions for every subsequent agency crawler: shared ABC compliance, direct source observation through the known Chrome profile using Playwright/CDP, and efficient collection with explicit CPU/memory management. These expectations must survive agent sessions and generated integration refreshes.

## What Changes

- Make `BaseTravelCrawler` inheritance, all abstract components, validated shared bundles and registry integration explicit onboarding requirements.
- Require Playwright attachment to the existing known-profile loopback Chrome session for DOM, traffic and website-used internal API observation when implementing or debugging an agency crawler.
- Require efficient request-based collection where observed source behavior supports it, with documented justification for necessary browser work and bounded resource use.
- Persist the policy in root agent instructions, OpenSpec context/rules, the workflow guide and agency onboarding documentation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agency-framework`: explicitly retain required ABC inheritance/components and shared orchestration; existing runtime enforcement is unchanged.
- `crawler-audits`: require source observation through the known operator Chrome profile for agency implementation/debugging and scoped sanitized evidence.
- `openspec-workflow`: make agency transport/resource decisions and their verification part of planning, and preserve these owner rules outside generated integrations.

## Impact

Policy/docs and canonical specs only; no crawler transport rewrite, schema migration, dependency change or service/browser operation. Existing Google/Neshan transport contracts, the operator session, source evidence, checkpoints and unfinished Tahagasht audit remain intact. New policy must not imply existing crawlers already satisfy future performance measurements.

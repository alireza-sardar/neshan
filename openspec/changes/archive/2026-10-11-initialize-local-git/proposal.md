## Why

The project has no Git repository. The owner requests a clean local baseline of the current files that respects the OpenSpec project contracts and private operational data boundaries.

## What Changes

- Initialize local Git on `main` and commit the existing source, tests, bundled geography, web assets, deliverables, documentation and OpenSpec artifacts.
- Extend ignore rules for tool caches and generated root search exports, retaining existing exclusions for environments, credentials, runtime archives and build outputs.
- Verify the staged inventory and record the baseline scope. Preserve existing incomplete OpenSpec work as active.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

No application requirement changes. An unchanged `openspec-workflow` preservation delta retains the complete Durable policy ownership requirement and its scenario, following the installed CLI's maintenance procedure.

## Impact

Local Git metadata, `.gitignore` and this change's artifacts only. No remote publication, runtime behavior change, dependency update, data migration or service/browser operation. Existing private archives, checkpoints, job data and generated search exports remain on disk outside the commit; all existing project contracts remain unchanged.

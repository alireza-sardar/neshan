## Why

During finalization of the new crawler skill, the owner specifies `agc` as the skill-family name and `agc-init` as the subskill responsible for developing a new crawler.

## What Changes

- Replace the intermediate `neshan-agency-crawler` name with the shared `agc` entrypoint.
- Add a separately discoverable `agc-init` subskill for new agency providers that reads the parent's common rules.
- Update UI prompts, project links and local discovery symlinks without duplicating policy or retaining the intermediate alias.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

No runtime or owner policy requirement changes. Preserve the full unchanged `openspec-workflow` Durable policy ownership requirement and both scenarios for installed-version maintenance validation.

## Impact

Two custom skill folders, narrow instruction/onboarding links and local discovery entries only. Preserve the prior skill-authoring archive, all generated integrations and ongoing agency/runtime edits. No browser, crawler runtime, deployment or application dependency changes.

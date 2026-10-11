## Why

The owner requests a reusable Codex skill for developing new agency crawlers under the permanent project rules. A discoverable skill should carry the practical development workflow while continuing to read the authoritative repository instructions and canonical contracts.

## What Changes

- Create `neshan-agency-crawler` with concise project-specific development/debugging guidance and Codex UI metadata.
- Keep the maintained skill in `.codex/skills/` and expose that same folder in the local Codex discovery directory without copying or overwriting other skills.
- Link the skill from project instructions and onboarding; verify its metadata, references and workflow decisions.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

No runtime behavior or policy requirement changes. Include the complete unchanged `openspec-workflow` Durable policy ownership requirement and scenarios as the installed-version preservation delta.

## Impact

New skill files, narrow instruction/onboarding links and this OpenSpec change. A local discovery symlink points to the tracked skill; no external service, browser, deployment, crawler runtime or application dependency changes. Preserve existing generated skills and concurrent unfinished Tahagasht work.

## 1. Runtime UI

- [x] 1.1 Remove agency-specific image suppression and use only image presence and `image.generic`.
- [x] 1.2 Render agency labels only from meta `name_fa`, including cards, details, filters and warnings.
- [x] 1.3 Drive preview warning and stale behavior from fixture state IDs without named agencies in runtime JavaScript.
- [x] 1.4 Update the preview guide to describe agency-neutral image handling.

## 2. Verification

- [x] 2.1 Add a registry-driven scan of runtime JavaScript assets for agency slugs and Persian names, plus focused image and preview-state tests.
- [x] 2.2 Run focused UI tests, the isolated baseline suite once, JavaScript syntax and diff checks; record outcomes and limitations.
- [x] 2.3 Strictly validate this change and compare its modified requirement with the canonical scenarios before normal archival sync.

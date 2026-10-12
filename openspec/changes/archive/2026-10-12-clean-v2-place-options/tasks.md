## 1. Place presentation

- [x] 1.1 Add one shared v2 place-visibility rule for reviewed Persian labels and same-name province/city pairs with identical eligible destination offer sets.
- [x] 1.2 Apply it to `/places` and destination facets while preserving direct filter IDs, useful zero-count choices and other facets.

## 2. Contract and audit

- [x] 2.1 Add regressions for Latin Istanbul, equal/different province-city sets, empty sets, and v1/version behavior.
- [x] 2.2 Document the deduplication rule and report registry/current-catalog before/after counts, query scope and limitations.

## 3. Verification and delivery

- [x] 3.1 Run focused and baseline `.venv/bin/python` tests, verify bounded reader resources where measurable, and strictly validate the change.
- [x] 3.2 Review explicit owned paths and prepare normal archive/spec synchronization without deployment or shared-catalog rebuild.

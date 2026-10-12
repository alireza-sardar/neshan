## 1. Retire active entrypoints

- [x] 1.1 Remove Hipersia from the shared registry and reject direct crawl/normalization while retaining read-only archive inspection.
- [x] 1.2 Update registry and historical Hipersia tests for retired behavior and preserved offline normalization.

## 2. Document and verify retirement

- [x] 2.1 Mark Hipersia retired in project usage and capability documentation; preserve the twelve-tour archive and explain reactivation prerequisites.
- [x] 2.2 Run focused and baseline `.venv/bin/python` tests, verify CLI/catalog gates and active catalog counts, and record the no-network/no-new-resource-measurement scope.
- [x] 2.3 Validate this change strictly before normal archive synchronization.

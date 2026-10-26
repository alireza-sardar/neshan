## 1. Persistence design and migration

- [ ] 1.1 Profile representative large bundles and select a measured bounded chunk size.
- [ ] 1.2 Design staged batch tables, manifest membership and crash recovery migration.
- [ ] 1.3 Add typed batch validation that preserves offer-owned relationships.

## 2. Transactional catalog writer

- [ ] 2.1 Implement the staged writer and atomic membership swap alongside the legacy writer.
- [ ] 2.2 Add rollback, abandoned-stage cleanup and version compatibility behavior.
- [ ] 2.3 Update base orchestration to use the validated bounded writer without a full duplicate clone.

## 3. Verification

- [ ] 3.1 Add regression tests for complete commit, failed replacement, stale chunk retirement and content equivalence.
- [ ] 3.2 Measure memory, CPU and elapsed time on the Istanbul workload; verify catalog/search output against legacy persistence.
- [ ] 3.3 Strictly validate, document migration/rollback and archive after implementation.

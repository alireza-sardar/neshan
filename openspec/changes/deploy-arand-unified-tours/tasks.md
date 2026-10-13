## 1. Merge and production configuration

- [x] 1.1 Merge the reviewed Arand preview and hotel-rate commits into main without unrelated changes.
- [x] 1.2 Add production Arand enablement and independent bounded refresh, with focused regression tests and rollout documentation.

## 2. Staged data migration

- [x] 2.1 Snapshot the live catalog, run bounded fresh Arand source collection into a separate staging catalog/archive, and record resource measurements.
- [x] 2.2 Rebuild the matching offer-search projection and verify offer ownership, price semantics, agency counts, and search/detail responses in staging.

## 3. Verification and deployment

- [x] 3.1 Run focused tests, the isolated baseline suite, benchmark, and strict OpenSpec validation.
- [ ] 3.2 Install the verified catalog and production enablement, run the guarded service deployment, and check local/public health without touching the operator browser.
- [ ] 3.3 Record actual evidence and rollback path, archive the validated change, validate canonical specs, and commit by explicit path.

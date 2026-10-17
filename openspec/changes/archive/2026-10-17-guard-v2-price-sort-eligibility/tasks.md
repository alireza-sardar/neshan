## 1. Audit and contract

- [x] 1.1 Reproduce the reported query against the shared catalog read-only and distinguish stored priced rows from eligible current offers.
- [x] 1.2 Record the full `tour-query-pricing` requirement delta, design, and compatibility decision before implementation.

## 2. Implementation and verification

- [x] 2.1 Make price-sort null ordering explicit without changing current-offer selection or the other explicit sorts.
- [x] 2.2 Add regressions for eligible priced/unpriced offers, strict/relaxed destination filtering, cursor stability, departure/duration sorts, and historical priced exclusion.
- [x] 2.3 Run focused and full baseline tests and strict change validation; record actual results and limitations. Validate canonical specs after archive.
- [x] 2.4 Archive through normal validated synchronization and commit only this change's files on main.

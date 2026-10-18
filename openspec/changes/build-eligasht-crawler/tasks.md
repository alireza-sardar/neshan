## 1. Source contract
- [ ] 1.1 Re-observe public search, pagination, price/guarantee, stock and booking-entry states in parked CDP context. (Completed: search-key polling and page count observed; no second calendar/flight endpoint observed.)
- [ ] 1.2 Implement bounded source discovery, archive, extraction, normalization and current classifier. (Implemented source-search 30-day × 3--7-night shards; live cohort verification pending.)
- [x] 1.3 Add source-shaped fixtures and zero-network offline normalization tests.

## 2. Shared integration
- [x] 2.1 Register the off-by-default provider, search facts and gated refresh.
- [ ] 2.2 Stage a private catalog and verify API/UI in light and dark owned CDP contexts. (Fixture-only preview completed; real source cohort pending.)

## 3. Verification and handoff
- [ ] 3.1 Run focused tests, baseline, bounded live crawl and measurements. (Tests passed; bounded live crawl blocked on source manifest.)
- [ ] 3.2 Strictly validate OpenSpec and retain this change active for preview approval.

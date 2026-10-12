## 1. Source and normalization
- [x] 1.1 Observe representative Tahagasht/Dalahoo source facts through operator CDP and record safe evidence.
- [x] 1.2 Implement reviewed shared gazetteer and agency-owned search adapters, N1–N8, retaining unknowns and provenance.
## 2. Backend
- [x] 2.1 Maintain atomic incremental offer projection and streamed existing-catalog rebuild.
- [x] 2.2 Implement bounded v2 matching, ranking, contextual facets, places, meta and versioned pagination.
- [x] 2.3 Add authenticated/CSRF v2 routes and safe detail selection without changing v1, quotes or frontend.
## 3. Verification
- [x] 3.1 Add endpoint, source mapping, same-offer, unknown/strict, date, price, pagination and v1 regressions; pass focused tests.
- [x] 3.2 Run isolated baseline suite, record actual results and limitations.
- [x] 3.3 Rebuild and measure real-catalog coverage, search/meta latency, CPU and memory; document contract/examples and migration.
- [x] 3.4 Record source/verification evidence and pass strict change validation.

After completed verification: normal validated archive, canonical validation and explicit-path commit. No deploy, push or service restart.

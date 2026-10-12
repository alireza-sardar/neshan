## 1. Ranking

- [x] 1.1 Implement active-predicate tiers, price/date precedence, deterministic bounded agency fairness and same-title diversity for `best` only.
- [x] 1.2 Bind cursors to the ranking algorithm and document the additive title metadata and unchanged explicit sorts.

## 2. Verification

- [x] 2.1 Test both-agency default mix, price/date tiers, stable cursors, repeated-title paging, third agency and unchanged explicit sorts.
- [x] 2.2 Measure five before/after top-20 mixes on the same shared catalog read-only; run focused and full tests plus read-only HTTP benchmark and record CPU/RSS.
- [x] 2.3 Strictly validate the completed change and confirm all archive prerequisites.

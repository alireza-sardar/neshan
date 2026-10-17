## 1. Reboot-safe refresh

- [x] 1.1 Add repository user service/timer units with corrected agency description, boot/calendar/persistent triggers, and existing single-instance refresh command.
- [x] 1.2 Document controller installation and reboot behavior in Telegram operations guide; verify unit syntax and schedule.

## 2. Search matching and ranking

- [x] 2.1 Exclude unknown selected destinations in both modes and tier explicit sorts by active-filter match before their sort keys; bump ranking cursor version.
- [x] 2.2 Update the unified search contract and add focused regressions for all explicit sorts, facets/totals and cursor behavior.

## 3. Validation and handoff

- [x] 3.1 Run focused tests and full isolated baseline, recording actual results and any limits.
- [x] 3.2 Strictly validate the completed change and record archive readiness.

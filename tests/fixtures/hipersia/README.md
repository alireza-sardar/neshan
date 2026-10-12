Sanitized public DOM fragments captured 2026-10-11 through the existing operator
Chrome using `scripts/audit_hipersia.py` and Playwright/CDP on loopback port 9339.
Only the two native lists and serviceContent of eight representative tours are
included. Scripts, forms, event/data attributes, ratings identity and bank-account
tables are removed. Source wording and unlabeled prices are preserved. These
fixtures establish parsing regressions, not current booking availability.

`relationships-synthetic.html` is a controlled fixture using the observed authored
section, hotel-night list and two-column price-table vocabulary. Its two repeated
hotel combinations, meals, future date and explicit panel reference are synthetic
association cases, not published Hipersia offers. Tests mutate it to exercise
missing members/references, spans and independent programs; live source checks
remain required and separate.

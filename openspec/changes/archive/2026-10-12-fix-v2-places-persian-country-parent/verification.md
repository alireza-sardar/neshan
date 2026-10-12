## Registry and endpoint audit

Audited on 2026-10-12 against the reviewed place registry and an isolated copy of the current catalog (`/tmp/neshan-v2-integration-catalog.sqlite3`). There are 36 foreign non-country places across 12 evidenced country codes (19 cities, 17 regions). Before the change, 17 city records selected a Latin region parent, including Istanbul → Istanbul, Dubai → Dubay, and Paris → Île-de-France. All 12 country codes have a Persian country record. After the change, all 36 records have their Persian country as `parent_name_fa`; zero have a Latin or self-English parent. A foreign place without a reviewed Persian country mapping has a null parent.

The real v2 places handler, queried with `q=است` on that isolated catalog, returned `place:ist` with `name_fa=استانبول` and `parent_name_fa=ترکیه`. The authenticated HTTP regression also covers Dubai and Paris. Iranian Tehran retains its reviewed Persian province parent. No shared catalog projection or deployed service was changed; this is a read-side display fix.

## Verification

- `.venv/bin/python -m unittest tests.test_tours_v2_contract_gaps tests.test_unified_tours_v2 tests.test_tours_v2_followup -v`: 41 passed in 1.542 seconds.
- `.venv/bin/python -m unittest discover -s tests -v`: 401 tests in 45.919 seconds, OK with one opt-in attached-CDP parser test skipped (`TAHAGASHT_TEST_CDP` not set).
- `openspec validate fix-v2-places-persian-country-parent --type change --strict --no-interactive`: valid.
- `openspec archive fix-v2-places-persian-country-parent --yes`: synchronized the modified browser requirement and archived the completed change.
- `openspec validate --specs --strict --no-interactive`: 27 passed, 0 failed.

No CDP observation was needed for this registry display fix. No source crawl, deployment, or service restart was performed.

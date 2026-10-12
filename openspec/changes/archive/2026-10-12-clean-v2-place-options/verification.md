## Read-only place audit

At 2026-10-12 16:47 UTC, `.venv/bin/python` scanned every record in `core/search_places.json` and queried `var/travel-catalog/catalog.sqlite3` with SQLite `mode=ro`. It used the v2 eligibility predicate (`qualified`, listing checked within 24 hours, unexpired validity, no incompatible-agency marker). The saved projection is `offer-search-3` and has 965 eligible offers at that time; the checked-out reader expects `offer-search-4`. Counts are a dated audit of indexed v3 IDs, not a successful v4 endpoint response or fresh source inventory check. No shared-catalog write or rebuild occurred.

| Audit | Before | After reader visibility rule |
| --- | ---: | ---: |
| Registry place choices | 487 | 462 |
| Latin/non-Persian `name_fa` choices | 17 | 0 |
| Same-name province/city pairs | 20 | 4 distinct-set pairs |
| Same-name pairs with identical eligible destination offer sets | 16 | 0 |
| Place choices represented by a current destination offer | 211 | 189 |

All 17 Latin labels were province records and all 17 appeared in current destination memberships. Eight additional Persian-labelled provinces were hidden because their city's eligible destination offer set was identical; five of those eight had current memberships. The remaining four pairs (تهران, اردبیل, قزوین and اصفهان) have different offer sets and remain separate. Examples: Istanbul province and city each had the same 255 eligible offers and now publish only the Persian-labelled city; یزد province and city each had 3 and now publish only the city; اردبیل province had 5 and city 3, so both remain. Region IDs and their exact matching semantics remain available internally. No translation or new geographic inference was made.

The visibility audit took 58.894 ms elapsed and 57.633 ms process CPU for 24 indexed SQL statements on 965 eligible offers; process `VmHWM` was 51,008 kB from `/proc/self/status`, including interpreter baseline. It made 0 upstream requests and used one read-only SQLite connection. A read-only three-call timing probe temporarily matched the reader constant to the saved v3 index **in process only**: meta took 153.88/3.31/2.30 ms (first/cached/cached), and `/places?q=Istanbul&include_empty=1` took 71.59/87.75/73.27 ms. This probes the reader path, not a v4 HTTP latency acceptance test.

## Verification and limits

- `.venv/bin/python -m unittest tests.test_tours_v2_place_options -v`: 5 passed. Includes authenticated HTTP Istanbul autocomplete, current facets, equal/different/zero-count province-city sets and old direct filter ID.
- `.venv/bin/python -m unittest tests.test_tours_v2_place_options tests.test_tours_v2_contract_gaps tests.test_tours_v2_followup tests.test_unified_tours_v2 -v`: 46 passed in 1.796 s, including existing v1 and typed version-mismatch regressions.
- `openspec validate clean-v2-place-options --type change --strict --no-interactive`: valid before implementation and after focused verification.
- `.venv/bin/python -m unittest discover -s tests -v`: 406 tests in 48.340 s, OK with one opt-in Tahagasht attached-CDP parser check skipped (`TAHAGASHT_TEST_CDP` unset).
- `git diff --check`: passed after baseline.
- `openspec archive clean-v2-place-options --yes`: synchronized the modified `telegram-tour-browser` requirement and archived this change as `2026-10-12-clean-v2-place-options`.
- `openspec validate --specs --strict --no-interactive`: 27 passed, 0 failed.
- No projection version bump: `offer_search` rows, gazetteer records, resolution and indexed ID meanings are unchanged. The version-3 shared catalog was not rebuilt; a version-4 rebuild remains a separate rollout prerequisite.

The existing operator Chrome was not used. This change interprets only saved catalog/gazetteer presentation data and does not alter an agency crawler or claim new website facts. Live Mini App screenshots and a v4 real-catalog HTTP check remain pending until the owner-approved version-4 projection rebuild and unified UI rollout; neither was authorized in this order.

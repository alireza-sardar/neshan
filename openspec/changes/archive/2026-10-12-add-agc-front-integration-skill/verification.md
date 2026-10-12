## Scope and method

Read-only dry run on 2026-10-12 16:27 UTC against `var/travel-catalog/catalog.sqlite3`, treating Dalahoo as a new integration. No crawl, catalog write, source request, deployed-service request, browser tab or service restart occurred. An inline `.venv/bin/python` audit opened SQLite with `mode=ro`, streamed Dalahoo `products.bundle_json` one at a time through `NormalizedTourBundle` and `miniapp.current_bundle`, then streamed eligible `offer_search.payload_json` rows. Its eligibility condition was `qualified=1`, checked within 24 hours, `valid_until` absent or in the future, and no `search_incompatible_dalahoo` marker. The matrix used the current `search_v2.predicates` SQL expressions on the stored projection for one stated value per filter. Counts describe this dated snapshot only.

**Version gate:** the saved index is `offer-search-3`; the checked-out reader/writer are `offer-search-4`. `UnifiedTours._connect()` raised `ProjectionRebuildNeeded: Offer index requires offline rebuild`, as intended. The matrix below probes the existing read-only projection directly; it is **not** a successful v2 HTTP response or a v4 benchmark. The shared catalog was not rebuilt for this documentation dry run.

## Dalahoo coverage and congruence

The bundle stream examined 909 Dalahoo bundles: 110 have `currently_offered=True`, and 110 pass `current_bundle` at 16:28 UTC. The stored projection has 113 fresh eligible offers across 109 tours. `dalahoo:33606` is the one product-level/current-bundle ID without a current projected offer: its saved fixed start is `2026-10-12T17:15:00+03:30` (13:45 UTC), about 2.7 hours before the audit, although its calendar day had not ended. The skill now requires reconciling such product-versus-offer timing differences rather than treating the counts as interchangeable.

Of 113 projected offers, 87 have an evidenced origin city, all 113 retain a meeting point, and all 113 mark route order known. Of 659 ordered stops, 393 resolve to reviewed places (59.6%); 25 are explicitly ambiguous and 241 remain unresolved. Comparable adult per-person IRR prices exist for 111/113; 110 price kinds are exact and 3 indicative. Dates are fixed for 113/113; availability is 90 available and 23 limited, each with a checked time. Trip kinds: 67 day trips, 45 group tours and 1 other. Hotels occur on 43 offers; no Dalahoo image was labelled generic. These are indexed offer facts, not inventory confirmation.

Representative resolved names and evidence: آرامستان دولاب → `place:attraction:ir:c807a415b7a9` (Dalahoo published trip geography); تبریز → `place:tbz` (Natural Earth populated places); کندوان → `place:attraction:ir:f65564fa17a2` (Dalahoo published trip geography); بازار تبریز → `place:attraction:ir:f6a09ba9f427` (Dalahoo published trip geography); جلفا → `place:city:ir:7f58eeed796e` (Dalahoo published trip geography). A registry-wide foreign parent audit found 0 non-Persian/self-English parents among 36 foreign non-country places.

Each search-filter row below uses one active filter on the same 113 offers. `match`, `contradiction` and `unknown` partition them. `unsupported` is an agency capability overlay and may overlap `unknown` (notably BB); live quote is a capability, not a search predicate. Query/trip kind are shared filters without a separate agency `FILTERS` entry.

| Filter value | Capability | Match | Contradiction | Unknown | Unsupported |
| --- | --- | ---: | ---: | ---: | ---: |
| Text `طبس` | shared | 4 | 109 | 0 | 0 |
| Origin city `place:thr` | partial | 83 | 4 | 26 | 0 |
| Destination Tehran province | partial | 42 | 15 | 56 | 0 |
| Date 2026-10-13 to 2026-11-12 | exact | 87 | 26 | 0 | 0 |
| Duration `day_trip` | partial | 67 | 44 | 2 | 0 |
| Nights ≥ 2 | partial | 37 | 74 | 2 | 0 |
| Trip kind `day_trip` | shared | 67 | 45 | 1 | 0 |
| Transport `bus` | partial | 75 | 12 | 26 | 0 |
| Meal plan `BB` | unsupported | 0 | 0 | 113 | 113 |
| Stars ≥ 4 | partial | 5 | 1 | 107 | 0 |
| Price ≤ 50,000,000 IRR | partial | 70 | 41 | 2 | 0 |
| Availability `available` | partial | 90 | 23 | 0 | 0 |
| Live quote | false | 0 | 0 | 0 | 113 |

For the Tehran-origin predicate, direct read-only SQL yielded 109 relaxed results (83 matched + 26 unknown) and 83 strict results; the 4 contradicted offers were excluded in both modes. This checks predicate behavior on v3 rows, not the authenticated v2 endpoint. Dalahoo `FILTERS.live_quote=False` and the branch UI's quote form is guarded by both `capabilities.live_quote` and `quote_inputs.supported`.

## Skill walkthrough and limitations

- Verified actual integration paths: Dalahoo `adapter.py`/`search_facts.py`; shared `offer_fact`, `AGENCIES`, `AGENCY_NAMES`, `VERSION`, `rebuild`; `SearchFilters.agency_ids`, `_warnings`, `_version` and `quote_inputs`; `miniapp.current_bundle`; reviewed gazetteer and Persian parent lookup. The dry run caught an incorrect `current_bundle` link in the first skill draft, which was corrected. It also exposed the product/offer timing difference, so the skill now requires reconciling those IDs.
- Read-only `git show unified-tours-ui:telegram_web/assets/unified-tours.js` confirmed agency chips use meta `name_fa`, switch to a searchable sheet beyond eight agencies, and show the quote form only with supported per-offer inputs. No `tahagasht` or `dalahoo` string occurs in that UI file. The branch is not merged into the main checkout. No 390 px light/dark CDP screenshots were captured; actual UI integration proof remains required when a compatible projection and feature-gated UI are available.
- The full HTTP contract, warning/failure isolation and real-catalog latency benchmark remain pending because the stored projection version is incompatible. Existing fixture-backed contract regressions were run separately below. No current source website or inventory observation was attempted in this skill/documentation change.
- Read-only matrix audit: 113 rows streamed; 0 upstream requests; 19.5 ms elapsed and process CPU; process `VmHWM`/`VmRSS` 51,172 kB, measured from `/proc/self/status`. Separate 909-bundle validation/current-bundle scan: 0.727 s elapsed, 0.721 s process CPU, `VmHWM` 53,496 kB. These measurements exclude Chrome and the deployed app and are not crawler or v2 HTTP benchmarks.

## Validation

- `python3 /home/sapo/.codex/skills/.system/skill-creator/scripts/quick_validate.py .codex/skills/<skill>` for `agc`, `agc-init` and `agc-front`: all three valid. (`.venv/bin/python` lacks PyYAML; system `python3` has it.)
- Relative-link check: all 24/8/25 links respectively resolved; no missing targets. Skill lengths: 80/94/100 lines.
- `.venv/bin/python -m unittest tests.test_unified_tours_v2 tests.test_tours_v2_contract_gaps tests.test_tours_v2_followup tests.test_telegram_tours -v`: 52 passed in 1.801 s.
- `.venv/bin/python -m unittest discover -s tests -v`: 401 tests in 50.716 s, OK with one opt-in attached-CDP parser check skipped (`TAHAGASHT_TEST_CDP` unset).
- `openspec validate add-agc-front-integration-skill --type change --strict --no-interactive`: valid.
- `openspec archive add-agc-front-integration-skill --yes`: synchronized the one added `agency-framework` requirement and archived this change as `2026-10-12-add-agc-front-integration-skill`.
- `openspec validate --specs --strict --no-interactive`: 27 passed, 0 failed.
- `git diff --check`: passed after archive. Only the explicit skill, routing, canonical spec and archived change paths are eligible for this commit; `.worktrees/` remains untouched.

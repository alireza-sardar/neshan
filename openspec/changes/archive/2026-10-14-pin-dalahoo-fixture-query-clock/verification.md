# Verification

## Root cause and scope

The two tests persisted fixtures observed on 2026-10-12. Their expected current counts included departures on 2026-10-13. `TourQueryService` correctly consults the actual UTC date for `departure_expired`, so those departures disappeared from its results on 2026-10-14. The original two-test reproduction yielded 2 instead of 4 and 2 instead of 3. The normalized fixture bundles remained current when evaluated at their own captured observation time; no production eligibility or source parsing defect was found.

Both tests now inject 2026-10-12 12:00 UTC into the query module's `datetime.now` dependency while preserving real `datetime` parsing methods. The provider test then advances that injected clock to 2026-10-14 and observes the count fall from 3 to 2. Thus the current-only expiry contract remains active. Only test files changed; no catalog, crawler, service, fixture or deployment data was written.

## Commands and results

| Command | Result |
| --- | --- |
| `.venv/bin/python -m unittest tests.test_dalahoo_narratives.NarrativeTests.test_persisted_offers_filter_against_exact_source_locations tests.test_dalahoo_provider.NormalizationTests.test_persisted_relationships_search_and_provenance -v` before editing | 2 tests, 2 failures, exactly the reported counts |
| `.venv/bin/python -m unittest tests.test_dalahoo_narratives tests.test_dalahoo_provider -v` | 36 tests run, all passed, 3.574 seconds command wall time |
| `.venv/bin/python -m unittest discover -s tests -v` | 474 tests run in 56.914 seconds, no failures, 1 existing attached-Chrome test skipped because `TAHAGASHT_TEST_CDP` is unset |
| `openspec validate pin-dalahoo-fixture-query-clock --type change --strict --no-interactive` | Passed |
| `git diff --check` | Passed |

This was a deterministic fixture-clock repair. No live source observation, crawl, Chrome attachment, production resource benchmark or service restart was performed. Existing sanitized source fixtures and their fixed observation timestamps supplied the relevant evidence; the production Dalahoo freshness and current-offer paths were not edited. The unchanged `tour-query-pricing` delta preserves the installed-version OpenSpec contract without inventing new behavior.

# Verification — Arand crawler (2026-10-13 UTC)

## Source observation and scope

- Attached Playwright to existing operator Chrome at loopback CDP `127.0.0.1:9339`; observed one existing context and preserved its operator-owned page. Opened and closed only a task-owned page. Inspected the home/category cards, representative fixed domestic, day-trip, foreign and everyday detail DOM, option-select behavior and observed network semantics. Did not submit registration or access private account data. The relevant tour facts were present in public HTML; no browser is used in recurring collection. Public, sanitized URL/selector/timestamp examples are in `docs/ARAND_CRAWLER.md`.
- Four primary listing seeds had 8, 17, 22 and 71 cards (118 distinct). The complete discovered map/RSS graph had 13 endpoints (10 complete, 3 404 aliases), 918 tour URLs, 683 blog, 256 destination, 4 listing, 3 static and 2 other URL records. Tour ID reconciliation: 75 listed-and-indexed, 843 sitemap-only, 43 listing-only; 961 distinct tour candidates in the archive. All 118 current-listing details were collected. The 843 sitemap-only candidates were not detail-reviewed and cannot be called an exhaustive site tour audit.
- Developer semantic review covered 24 distinct fixed-date programs: 20 travel routes have checksum-bound stop/stay annotations; three workshop events lack a tour route and one free walking meetup template has no authored day program. Source-drifted prose remains noncurrent pending review. The private catalog has 37 current/81 noncurrent listed bundles, plus 843 sitemap-only noncurrent candidates. The current mix is 30 exact IRR and 7 partial mixed-currency `from` offers. One China candidate has a source stay-night conflict; one Tehran city trip has a date conflict.

## Commands and actual outcomes

| Check | Result |
| --- | --- |
| `.venv/bin/python -m unittest tests.test_arand_provider -v` | 12 passed |
| `.venv/bin/python -m unittest discover -s tests -v` | 450 run in 42.917 seconds; OK, 1 skipped |
| `openspec validate onboard-arand-tour --type change --strict --no-interactive` | Valid |
| Private `arand.cli normalize --force-normalize` | 118 saved, 0 failed, 0 HTTP requests, 3.007 seconds, 1.738 CPU seconds, 65,320 kB process VmHWM |
| Private `arand.cli normalize` repeat | 0 saved, 118 skipped from checkpoints, 0 HTTP requests, 0.173 seconds; verifies resume/unchanged inputs |
| `miniapp.current_bundle` over all 118 private Arand bundles | 37 eligible, matching source classifier; excluded China sample false and current Oman/domestic samples true |

The full listing-detail crawl saved 118/118 with 121 HTTP requests, 6,623,767 response bytes, 97.249 seconds elapsed, 6.086 process CPU seconds and 85,160 kB fresh-process `VmHWM`. Targeted parser-fix recaptures: domestic 39/39 with 44 requests and 84,536 kB `VmHWM`; foreign 8/8 with 13 requests and 71,656 kB `VmHWM`. Final sitemap-family backfill used 14 requests, and repeat discovery showed a 24-hour cache (8 requests to stamp old unavailable aliases, then 5 including four listing seeds and robots). Peak active request count was 1 in these paced runs, under the configured pool maximum of 2. These values exclude operator Chrome and do not claim whole-service or long-term resource bounds. The initial `--max-tours 2` run truthfully reported `budget_exhausted=true`; the full 118-detail run reported false.

Spot checks of persisted normalized bundles against the owned source detail: 9124 kept six ordered stops, one eco-lodge night, 22 Mehr departure and 89,000,000 IRR; 9146 kept its `.daily` day prose and three ordered stops without a fabricated hotel; 9107 kept a four-night named Muscat hotel and separate 400,000,000 IRR + USD 490 per-person components; 9203 kept three two-night hotel categories, source order and separate IRR/USD/visa components, with Istanbul only as flight transit. 8223 retained its 12 stay rows but remained noncurrent for conflict with the advertised 11-night label. No public booking was submitted.

## Handoff and limitations

Arand remains `tours_enabled=False`, so this change does not publish it in unified Tours. `$agc-front` must create the search adapter, prevent mixed-currency IRR comparability, measure place/filter coverage and UI performance, and obtain a separate rollout decision. Type 4 “everyday” pages have no observed selectable date; the broad JSON-LD dates and temporary-reservation control do not pass the timing gate. Three declared map aliases returned 404. Source freshness expires after 24 hours; the 37 count is a dated private observation, not durable inventory.

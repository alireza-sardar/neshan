## Scope and source evidence

- Date: 2026-10-13 UTC. This is an isolated branch and private SQLite snapshot, not the running Telegram service or a production crawl. The private Arand archive contains 118 listed detail captures; 37 passed the source classifier (30 exact IRR and 7 partial mixed-currency fixed executions). The other 81 listed details remained noncurrent; 843 sitemap-only candidates were not newly qualified here.
- The prior source audit in `docs/ARAND_CRAWLER.md` records sanitized listing/detail/booking observations and capture times. In this change an owned tab on the operator's existing Chrome CDP session rechecked [execution 9203](https://arandtour.com/tour.cfm?id=9203): `#glance_tour` displayed the 24 Mehr fixed date, IRR 205,000,000 plus USD 1,295 per person, and an additional USD 45 visa; `#information_form` showed an enabled temporary reservation; `.itinerary .eachday` had eight ordered rows. The price and date were checked against the archived normalized execution. No reservation was submitted. One pre-existing operator tab was left open; the owned tab was closed.
- Offline re-normalization of the 118 archived details saved 118 bundles with zero HTTP requests and no failures (1.941 s elapsed, 1.195 s process CPU, 65,560 kB `VmHWM`). The sequential private import saved 118 bundles, 37 qualified (19.788 s, 53,688 kB `VmHWM`). The private `offer-search-5` rebuild indexed 1,500 bundles across enabled agencies (6.629 s elapsed, 6.587 s CPU, 99,644 kB `VmHWM`). These fresh-process memory measurements exclude Chrome; no shared catalog was written.

## Preview contract and coverage

- `ARAND_TOURS_PREVIEW=1` was set only for the private process. Without it Arand remains registered but disabled for v2. The local runner at `http://127.0.0.1:8791/#tours` used `var/arand-preview/catalog.sqlite3` and a disposable loopback-only session. HTTP smoke returned 200 for `/meta`, `/places`, `/search`, and detail. The Arand filter returned 37 results, with 20/20 Arand on the first page; selected detail had one owned offer and `live_quote=false`. Search warnings: zero. V1 exclusion is covered by the contract test.
- At the 11:39 UTC benchmark, the private snapshot had 855 fresh Tahagasht offers, 24 fresh Dalahoo offers, and 37 Arand offers. Dalahoo had 113 qualified rows stored, but most had passed the existing 24-hour source freshness cutoff in this unrecollected snapshot; the preview did not refresh them or relax eligibility. These counts are time-sensitive.
- Arand: 37/37 fixed-date, 24 group tours and 13 day trips, 30/37 comparable exact IRR prices and seven mixed `from` prices excluded from IRR comparison. Evidenced city: 17/37; exact meeting point: 37/37. Ordered stops: 286, with 6/286 resolved to reviewed canonical places; unresolved names remain visible and filter-unknown. Source-labelled visited province/country facts resolve for 32/37 offers, separate from stop order. Examples: `مازندران` → reviewed province (11 offers); the exact source phrase `اردبیل گیلان` → both reviewed provinces (four); `خراسان` remains ambiguous. No city is defaulted to Tehran.

### Per-filter congruence over 37 eligible Arand offers

The columns are match / contradiction / unknown / unsupported. Each row was counted from the indexed offer predicates in the private catalog with the stated filter; unknown offers appear only in relaxed mode.

| Filter example | Match | Contradiction | Unknown | Unsupported |
| --- | ---: | ---: | ---: | ---: |
| Query `کویر` | 12 | 25 | 0 | 0 |
| Origin city Tehran | 17 | 0 | 20 | 0 |
| Destination Mazandaran | 11 | 0 | 26 | 0 |
| Date 2026-10-15..2026-11-01 | 24 | 13 | 0 | 0 |
| Day-trip bucket | 13 | 24 | 0 | 0 |
| At least one night | 24 | 13 | 0 | 0 |
| Group-tour kind | 24 | 13 | 0 | 0 |
| Bus | 29 | 7 | 1 | 0 |
| BB meal plan | 0 | 0 | 0 | 37 |
| Minimum four stars | 4 | 1 | 32 | 0 |
| IRR price at most 100,000,000 | 21 | 9 | 7 | 0 |
| Available status | 35 | 2 | 0 | 0 |

## UI and resources

- Owned CDP tab at 390 px showed Arand as a shared agency filter chip, its fixed-date cards, separate meeting point and ordered route, day-trip duration, detail itinerary and no live-quote form. Light/dark screenshots are under `var/arand-preview/` (`arand-daytrip-390-*.png`, `arand-mixed-card-390-*.png`, `arand-mixed-detail-after-*.png`). The foreign 9203 card/detail showed the two base currencies and separate visa fee after the generic UI change. Browser DOM assertions confirmed two ordered `<bdi dir="rtl">` components, separate visa and no quote form. The operator tab count was one before and after.
- `ARAND_TOURS_PREVIEW=1 ../../.venv/bin/python scripts/benchmark_tour_search.py --catalog var/arand-preview/catalog.sqlite3 --samples 120 --output var/arand-preview/benchmark-final.json`: search HTTP p95 110.54 ms (120 samples), meta HTTP p95 7.415 ms, cold search p95 213.034 ms (11 samples), cold meta 116.406 ms; 9.134 s elapsed, 9.113 s CPU, 119,712 kB process peak RSS (`/proc/self/status` `VmHWM`). Zero upstream requests, one SQLite worker, pending cap 16, max 50 rows, 32 cache entries/4 MiB. This is an in-process HTTP/TestClient benchmark, not a concurrent or deployed-service measurement.

## Verification and limits

- Focused: `../../.venv/bin/python -m unittest tests.test_arand_provider tests.test_arand_tours_preview tests.test_unified_tours_v2 tests.test_registry_driven_tours -q` — 47 passed.
- Baseline: `../../.venv/bin/python -m unittest discover -s tests -v` — 456 ran, OK, one skipped; `var/arand-preview/baseline-tests-final.log`.
- Generic UI: `node tests/unified_tours_ui.test.cjs` — passed. Private preview HTTP endpoints and 390 px light/dark DOM/screenshot checks passed as scoped above.
- `openspec validate preview-arand-unified-tours --strict --no-interactive` — valid. Canonical validation and archive results are recorded after synchronization.
- Remaining limits: 280/286 Arand stop occurrences lack reviewed canonical place IDs; the seven foreign prices are partial and not comparable to a single IRR total; the snapshot does not prove final inventory; 843 sitemap-only candidates were outside this bounded integration. No public deployment, service restart, production flag change or shared catalog rebuild was performed.

Normal validated archive synchronized the Arand requirement into `openspec/specs/arand-tour-crawler/spec.md` and moved this change to `openspec/changes/archive/2026-10-13-preview-arand-unified-tours/`. `openspec validate --specs --strict --no-interactive` then passed 28/28 canonical specs.

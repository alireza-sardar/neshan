# Dalahoo candidate examination, 2026-10-12

This work examines the combined discovered cohort after complete sitemap discovery.
Discovery, fetched facts, qualification decisions and normalized database acceptance
are separate outcomes. Completion is measured against the discovered graph plus the
three primary listings, not every possible unindexed page or confirmed inventory.

The implementation change is `qualify-dalahoo-discovered-candidates`. Its verification
record will retain final commands, reconciliation and resource observations. The
cohort completed at 12:20 UTC with all 939 candidates examined and zero unresolved
failures/due/pending semantic decisions.

## Interpretation and ownership

The [49-capture manifest](../tests/fixtures/dalahoo/qualification-manifest.json)
records source URL/time/hash, full program fingerprint, review ID and fixture hash.
It extends the [38 earlier narrative interpretations](DALAHOO_NARRATIVE_REVIEW.md).
Review annotations retain field claims, owner selectors, ordered locations, stays,
applicable modes, optional exclusions and contradictions. A changed fingerprint
requires semantic review. Each departure's date, fare and booking state remains
independent of a shared itinerary fingerprint.

| Representative ID | Source interpretation and persisted meaning |
| --- | --- |
| 33426 | Tehran/Karaj are alternative boarding locations with independent 05:00/05:45 times, separate owned offers/departures and the same 2.7m toman execution fare. Karaj is not an itinerary visit. |
| 33453 / 33581 | Optional Baliran hot spring stays outside mandatory stops in the former; explicit included visit is retained in the latter. |
| 33457 / 33459 | Prose travel sequence is authoritative over title order; Ahār's return after Shokrāb is retained as a repeated visit. |
| 33472 / 33488 | Explicit walking endpoints and walking/BRT modes are retained; no inferred Tehran return or connecting stops. |
| 33517–33526 | Cinema venue is the actual location; film plot geography and release years are not route/departure facts. Vehicle travel is not applicable to the reviewed onsite event. |
| 33543 | Workshop venue conflicts between the program and labelled venue; excluded as source conflict. |
| 33606 | Explicit free walking outing has a known zero base fee; optional cable-car return is not mandatory included transport. |
| 33626–33630 | Book discussions occur at Shahr Ketab Shariati; book languages/story settings do not become tour geography. |
| 33662 | Marble Palace visit does not imply travel to Isfahan merely because a dome is compared with Sheikh Lotfollah. |
| 33670 | Dulab cemetery's explicit walking program is reviewed and normalized; it is no longer excluded for missing route implementation. |
| 33672 | Cinema Azadi registration is free, but an additional mandatory ticket is unpriced: partial base price, no zero final total. |
| 33673 | Contestant admission is 1.5m toman with 500k menu credit retained as nonadditive context; free spectators and the prize are separate. |
| 33482 / 33681 | No explicit included transport/walking claim in the observed facts; mode remains unknown. |
| 33586 | Isuzu is a brand-only vehicle description; the generic subway icon does not prove vehicle taxonomy. Mode remains unknown. |
| Future trekking pages | Explicit “price will be announced” remains unknown price, a source limitation distinct from unfinished extraction. |

Foreign complete hotel groups and mixed/additional airfare retain the earlier
source-owned accommodation/rate associations. Prices are base rates, not synthesized
final mixed-currency totals. Every published offer still requires agency confirmation.

## Database acceptance and resume

Source facts and per-candidate decisions live in `var/dalahoo/archive.sqlite3`.
Validated normalized bundles and shared checkpoints live in
`var/travel-catalog/catalog.sqlite3`. Normalized noncurrent facts remain identifiable;
retired redirects have a separate dated response record, without fabricated bundles.
Decisions record source/membership hashes, source/check times, normalizer version,
reasons and catalog acknowledgement. Missing primary membership is not stale detail.

```bash
.venv/bin/python -m travel_crawlers dalahoo qualify --max-tours 0 --max-requests 500 --seconds 1200
.venv/bin/python -m travel_crawlers dalahoo status
.venv/bin/python -m travel_crawlers dalahoo normalize --max-tours 0 --force-normalize
```

Repeat bounded qualification runs sequentially until all cohort candidates are
examined. Failed/budget-limited/stale or prospective unreviewed decisions cannot
count as completed approval. Use explicit bounded retries for failures; the status
command reads without collection. Shared ABC validates and persists each bundle.
Local database acceptance does not deploy or enable a Telegram agency selector.

## Independent browser observations

Existing operator Chrome over loopback CDP was used with owned anonymous contexts,
public scoped requests and no booking submissions. Existing operator tabs/profile
were preserved. Historical 32968 is expired/closed; visa 19267 is not a current tour.
Retired 17743 redirects to the public destination 18946 without a detail fetch of
that target. Additional checks covered generic vehicle icons and missing walking
mode fields. These observations do not fill absent source claims by inference.

Ten representative comparisons covered day/urban/onsite/boarding/event cost and
conflict cases. Nine initially passed; the boarding comparison incorrectly expected
one composite origin and was corrected to compare both source-owned alternatives.
The targeted boarding recheck passed. A final seven-page persisted catalog comparison
passed for 33426, 33672, 33673, 33374, 33375, 33612 and 33675. Evidence remains sanitized
under `var/health/dalahoo-qualification-*`; a compact final manifest will accompany
completed verification. These are dated public-source checks, not availability of
seats for a party or a private booking quote.

## Final dated acceptance

| Decision | Candidates |
| --- | ---: |
| Approved |110|
| Explicitly rejected |729|
| Source-incomplete |68|
| Source conflict |2|
| Retired redirect |30|
| Unexamined / failed / pending semantic review |0|

All 909 valid captured bundles are saved in the local shared catalog. Approved
products own 114 offer choices; four extra choices preserve boarding alternatives.
All saved bundles validated and relational identities, offer/departure links and
price-component projections reconciled with zero inconsistencies. The 30 retired
URLs retain separate response evidence without fabricated normalized tours.

The [approved tour fields](../openspec/changes/archive/2026-10-12-qualify-dalahoo-discovered-candidates/approved-tours.json)
and [complete candidate decisions](../openspec/changes/archive/2026-10-12-qualify-dalahoo-discovered-candidates/candidate-decisions.jsonl)
are dated public evidence, not live inventory. Focused 66 tests passed; the full
360-test suite passed 359 with one opt-in check skipped. The final 51-page HTTP pass
used 62 requests,199.753s wall,5.035s Python CPU and89,704KiB peak Python RSS; actual
peak 4 requests. The preceding 306-bundle pass used315 requests over1200.234s with
26.321s CPU and97,216KiB peak RSS. Chrome/whole-service idle memory is excluded.

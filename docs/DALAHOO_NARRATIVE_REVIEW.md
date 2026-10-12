# Dalahoo narrative interpretation and coverage — 2026-10-12

## Defect and correction

The initial provider extracted complete daily text but accepted only two reviewed
itinerary hashes. It then labelled other normalization failures as source-page
exclusions. The source could have an enabled future booking while our code still
reported it as noncurrent. This was incomplete normalization, not proof that the
tour was unavailable.

The developer LLM read the distinct source programs, stay/meal sections, labelled
facts and price conditions in this session. Those interpretations are maintained
in [program_reviews.json](../travel_crawlers/agencies/dalahoo/program_reviews.json):
38 reviewed programs, ordered day-owned visits/returns, lodging ownership and
semantic notes. The two earlier day/event rules are preserved. Each review links a
public representative ID, source URL, capture time/hash and owning day selector.
The [fixture manifest](../tests/fixtures/dalahoo/narrative-manifest.json) links every
review to a sanitized captured detail fixture. This is development-time LLM
interpretation compiled into deterministic offline rules, without recurring LLM
calls or browser collection.

Reviews are keyed by the entire normalized program, excluding execution dates.
Identical programs reuse the interpretation; each execution independently reads
its own origin, dates, fare, lodging cells and registration/capacity. Materially
changed prose requires semantic review. Changed or additional lodging cells cannot inherit an
old hotel's association; the complete owned label set must match, ignoring only
exact responsive copies. Pending review is distinct from source unavailability.
This conservative change detection means future new programs need further
review; it is not a general Persian-language understanding engine.

## Explored scope and outcomes

The attached operator Chrome showed **66 type-2 listing IDs**. List/date/card
buttons reveal different views of already-loaded content; the card view displayed
66 cards. All 66 IDs matched the independently collected HTTP membership. The
browser observed only public document traffic in this restricted read-only lane;
registration/booking endpoints were not submitted.

All 66 detail pages plus the owner's two foreign examples were captured and
normalized: **68 validated persisted bundles, 45 current published offers**
(**43 domestic + 2 foreign**), **23 noncurrent**, **zero pending program reviews**
in this captured scope. All **38 distinct programs** were interpreted, including
three meaningful variants in departure/activity/stay wording. The
[per-execution coverage manifest](DALAHOO_REVIEW_COVERAGE.json) lists URLs,
timestamps/hashes, review IDs, dates, original fares and reasons.

This covers the observed type-2 listing and two foreign examples, not the complete
Dalahoo website or confirmed seats. Future captures can change counts. Other
previously archived templates, such as 33670, still require separate review.
The diagnostic catalog is isolated under `var/health/dalahoo-expanded/`; Dalahoo
has not been deployed or added to the Mini App's agency selector.

### Owner examples

| ID | Interpreted result | Published fare meaning |
| --- | --- | --- |
| [33375](https://dalahoo.com/trip.cfm?id=33375) | Current; 7–14 Aban 1405; IKA origin; daily Lycian hiking route through Antalya, Fethiye, Kayakoy, Oludeniz, Babadağ/Ovacik, Faralya, Alinca, Kaş, lighthouse, Adrasan, Olympus and Çıralı, returning through Antalya to Tehran; six owned hotels | 1,000 USD/person in double room or 1,400 USD/person in single room; additional airfare is indicative, about 70m toman; partial price |
| [33374](https://dalahoo.com/trip.cfm?id=33374) | Current; 17–26 Aban 1405; IKA origin; Ho Chi Minh/Saigon visits and returns, Mekong, Da Nang/Hoi An, Hanoi/Ninh Binh, Halong cruise and Tehran return; four owned stay members | 1,750 USD/person double or 2,250 USD/person single; additional airfare about 125m toman; partial price |
| [33612](https://dalahoo.com/trip.cfm?id=33612) | Current; 21 Mehr 1405 at 22:30 Tehran local; exact Argentine meeting point; Kandovan, Tabriz, Jolfa and ordered attractions/returns; 2 Il Goli five-star hotel nights + 1 vehicle night | 19,550,000 toman/person; supplements remain separate conditions |
| [33675](https://dalahoo.com/trip.cfm?id=33675) | Current; 21 Mehr 1405 at 23:00 Tehran local; Argentine meeting point beside Beyhaqi terminal; Kermanshah, Palangan, Sarvabad/Oraman, Marivan stays, Zhalaneh, Hajij/Daryan/Bel and Negel en route to Sanandaj | 16,950,000 toman/person; 2 Nashinga Benar Marivan eco-lodge nights + 1 vehicle night |

No final mixed-currency sum, exact flight number/time, room inventory or guarantee
is inferred. Foreign adult per-person base rates bind the entire fixed hotel
group. Additional airfare stays outside that displayed rate. Unlabelled traveler
basis stays unknown. Visa-fee and local-flight-direction wording in the Vietnam
page remains original/conflicting text in the review/policies; it cannot establish
a complete total or flight timetable.

### Actual source limitations

Reasons overlap: 16 noncurrent executions lacked a coherent published fare,
8 lacked enabled registration, 4 had unspecified primary vehicle mode,
3 lacked positive capacity, and 1 had conflicting lodging locations.
For 33385, the daily overnight footer says Lahijan while the stay table specifies
Siahkal; both are retained and the conflict prevents qualification. An Isuzu model
alone does not establish bus mode. Explicit minibuses do normalize as bus mode,
with their original vehicle description. Prices “announced soon” remain unpriced.

Panoramas of Tateh/Zhivar/Selin are not visits. A target named before an en-route
visit does not put that arrival first. Repeated actual returns remain ordered;
continuing the same overnight visit is not another movement. Hotel display order
is independent of travel chronology. Anonymous lodging categories and camps stay
categories, not fabricated named hotels. Vehicle-only overnight travel creates no
hotel. Responsive repeated stay cells do not multiply nights. Fractional days
remain original metadata, rather than rounded days.

## Verification and resources

[Independent CDP detail evidence](../tests/fixtures/dalahoo/cdp-narratives.json)
compares eight persisted representatives: 33374, 33375, 33612, 33675, 33385, 33558,
33623 and 33667. All recorded title, complete day text, hotel membership/name,
exact-origin and applicable enabled-registration/fare/review checks passed.
The [listing evidence](../tests/fixtures/dalahoo/cdp-narrative-listing.json) records
the 66 IDs, view controls and traffic. This used an owned anonymous context on
existing loopback CDP 9339. Operator tabs/profile were preserved; no booking POST,
private identity, cookies or credentials were read or retained. No inventory API
was verified by these read-only checks.

Measured in fresh Python processes with monotonic wall time, process CPU time and
Linux `/proc/self/status` VmHWM; shared Chrome and Playwright driver excluded:

| Workload | Requests | Decoded bytes | Wall | CPU | Peak Python RSS |
| --- | ---: | ---: | ---: | ---: | ---: |
| 3 listings + 68 public detail captures | 71 | 5,171,082 | 251.590s | 4.591s | 85,868 KiB |
| Offline reprocess of all 68 bundles | 0 | 0 | 2.071s | 1.693s | 61,084 KiB |
| Type-2 CDP investigation, one navigation | Browser | Not measured | 9.739s | 0.594s | 64,156 KiB |

The first two runs used one active HTTP request, pool limit two, minimum 0.8s
spacing, 180-request/600-second budgets and 4MiB decoded response caps. Stored
review rules are additionally bounded to 100 entries/128KiB, loaded once; evidence
and raw archives are not loaded wholesale by recurring collection. CLI-owned
HTTP/SQLite resources close on completion. Measurements describe these workloads,
not a universal memory peak or full-service performance.

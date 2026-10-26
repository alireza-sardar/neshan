# Source qualification evidence — 2026-10-17

## Scope and safeguards

This is a bounded, public-source qualification audit, not a crawl. The operator
Chrome session at loopback CDP was used through one owned Playwright context at a
time; each context was immediately parked at the lower left using
`cdp_small_window.small_page` and was closed after the observation. No operator
tab was inspected, changed, resized, or closed. No login, cart submission,
registration, payment, cookie, authorization header, opaque search key, or
personal data was retained.

The audit made 13 manual anonymous HTTP GET requests across the two sources plus
2 anonymous, read-only Eligasht search POST probes. Requests were single-flight,
at least 0.8 seconds apart, with a 12-second timeout and a 2 MiB retained-body
cap. The CDP observations were bounded to Eligasht's hub plus four destination
search windows and Ghasedak24's hub plus two destination pages. This is not a
claim of full listing, sitemap, inventory, or booking-flow coverage.

## Eligasht — restricted go for a later implementation audit

### Ownership, discovery, and observed API

At `https://www.eligasht.com/tours`, the rendered public site identifies
Eligasht as the booking storefront and exposed 19 distinct `/tours/<slug>`
destination routes in the inspected navigation. These are route/search seeds,
not individually current offers. The page is Next.js SSR; its `__NEXT_DATA__`
contains landing/search metadata but not hotel, departure, or price facts.

For `https://www.eligasht.com/tours/istanbul`, the rendered route's default
search was IKA to IST, 2026-10-20 through 2026-10-23. Browser traffic used
`POST https://api2.eligasht.com/api/tour/search`. The public response began with
`isFinished: false`, then completed with `isFinished: true`, a first page of 20
hotel choices, and a result pagination count of 1,224. The count is only the
search-result total for that one observed date/party window; it is not an
available-tour count or an inventory claim.

The completed response associated each hotel/room result with its own price,
board, room title, remaining-room field, and separate selected flight legs.
Five of the 20 first-page rooms had a positive `remainRoom` value (10); the
remaining 15 displayed zero. The response also showed positive seats (5) on
both selected flight legs. The rendered card showed an enabled public
"انتخاب اتاق و ادامه رزرو" action. One attempted public card action opened a
hotel-information view; this audit deliberately did not continue to passenger
or payment steps. A later repeat did not render result buttons in the same
window, so the specific UI transition is not stable enough yet to certify the
whole booking flow.

One displayed hotel amount was implausibly large relative to neighboring rows.
That is a source-response quality issue to validate per option, not a value to
normalize or use for a comparable price. The page displayed the normal result
amount as a total for two passengers and a derived per-passenger "from" amount;
a future collector must preserve the party/occupancy basis and not treat the
total as a per-person package fare.

An anonymous direct POST of the observed public search shape, without cookies
or authentication, also returned a finished Istanbul result. The repeat probe
returned 65,849 bytes in 1.11 seconds wall time, used 0.017 seconds process CPU,
and observed 53,664 KiB process VmHWM. The measurement excludes Chrome and is
one response, not a crawler performance guarantee. The transient search key and
other opaque values were not retained in this record.

### Representative result-window funnel

| Scope observed through CDP | Windows | Outcome after bounded wait | Current-candidate conclusion |
| --- | ---: | --- | --- |
| Tour hub/navigation | 1 | 19 destination-route seeds | Discovery only |
| Istanbul | 1 | completed: 20 first-page hotel results; 5 rooms positive, 15 zero; flights positive | 5 inventory-bearing room choices are candidates pending per-choice booking-flow and price sanity checks |
| Antalya | 1 | remained `isFinished:false`, no hotels/prices in bounded wait | unknown, not current |
| Delhi | 1 | completed with no hotel result | unavailable for the sampled date/party window |
| Ahwaz | 1 | remained `isFinished:false`, no hotels/prices in bounded wait | unknown, not current |
| Ankara | 1 | remained `isFinished:false` on two observed responses | unknown, not current |

There was no source-wide past/sold-out count: the bounded route windows are
search states, not an exhaustive offer listing. In the only completed result
window, `remainRoom=0` is a negative per-room stock signal, while a positive
remaining room plus positive flight seats is an availability candidate. A later
provider must form its own per-offer current classifier, refresh it frequently,
and never publish a pending/empty search state as available.

### Quality matrix

| Gate | Result | Evidence and limit |
| --- | --- | --- |
| Product/discovery | partial | destination route seed and hotel/room result identities appear in public API; full pagination and stable result identifiers still need review |
| Route/origin/stops | partial | Istanbul API window explicitly gave IKA → IST with selected return leg; intermediate stop/stay itinerary was not published in the observed result |
| Timing/duration | evidenced for restricted window | exact 2026-10-20 to 2026-10-23 travel window and three-night hotel search; other route defaults were pending/empty |
| Transport | evidenced for restricted window | separate named/numbered charter flight legs, airport codes, times and remaining-seat values |
| Accommodation | evidenced for restricted window | hotel, room, board and room-level association; city/stars need field-by-field adapter verification |
| Price | partial | Toman amount, total-party scope and UI-derived per-passenger "from" shown; price anomalies and inclusions/exclusions need validation per room/flight option |
| Current offer | partial | completed fresh result with positive room and flight availability plus public continuation action; final room-selection/booking transition was not completed |
| Collection quality | partial | anonymous API works for one observed public search shape; `www.eligasht.com/robots.txt` disallows `/api*` on that host, while `api2.eligasht.com/robots.txt` returned 404. No permission is inferred from that distinction. |

### Sitemap, robots, terms, and overlap

`www.eligasht.com/robots.txt` returned 200 and declared the main sitemap plus a
blog sitemap. The main sitemap index contains 12 children; its
`sitemap_tour_1.xml` child contains 3,691 tour-route URLs. The blog index
contains 10 children. This is an inventory of sitemap roots only: neither child
graph was traversed, so sitemap/detail coverage is pending for implementation.
`api2.eligasht.com/robots.txt` returned 404. A bounded public landing-page link
scan found no clearly labelled terms/policy path; that is not evidence of an
absence of terms. An implementation owner must review applicable terms and ask
for source permission if required before recurring API collection.

Eligasht is a first-hand branded storefront rather than an observed distributor
card. Its Istanbul/Antalya/Ankara/Dubai-style outbound destinations overlap the
destination scope of Tahagasht and the proposed Alibaba crawler, but this audit
did not establish duplicate offer identity. It does not overlap Dalahoo's
fixed-date group-tour model, Arand's authored packages, or Narvan's eco/group
tours at an offer level.

### Verdict and rough plan

**Restricted scope, worth a follow-up implementation audit.** Begin only with
finished direct-search responses for date/party windows where the exact origin,
destination, paired flights, hotel/room association, sane price and positive
room/seat status are all present. Use pooled, paced HTTP only after legal/terms
review; capture the public query semantics from the browser without retaining
opaque keys. Bound date combinations, API pages and result rows; reject pending,
empty, zero-room, zero-seat, anomalous-price, or incomplete options. Do not
claim destination/SEO pages, sitemap entries, or a single sampled result page
are current offers. A later implementation must inspect the room-selection
transition, cancellation/sold-out presentation, pagination termination and
price composition before registration.

## Ghasedak24 — decline for current Tours scope

### Findings

The public branded hub at `https://ghasedak24.com/tour` renders six featured
cards with Persian "شروع از" prices (for example Phuket, Pattaya, Bangkok,
Bodrum, Marmaris and Kusadasi). Each inspected card links to `tel:02175269`,
not to a package/departure detail. The hub search exposes origin/destination and
date controls, but the inspected cards do not supply a tour ID, date, hotel,
transport, inventory or a public booking action. The Turkey and Antalya
destination pages were editorial/contact pages: no live tour API was observed,
no per-departure price was present, and the rendered text directs users to call
support for precise price/registration.

This establishes a branded source presentation, but not whether Ghasedak24 owns
or merely promotes the underlying packages. A telephone contact card is a
generic contact path, not source-owned offer-level booking evidence.

| Gate | Result | Evidence and limit |
| --- | --- | --- |
| Product/discovery | unsupported | six landing teasers but no source package/departure/detail identity |
| Route/origin/stops | unsupported | destination SEO prose, no offer-owned route sequence |
| Timing/duration | unsupported | no selectable/date-bound featured departure |
| Transport/accommodation | unsupported | generic explanatory text only |
| Price | ambiguous | six "from" Toman teasers; occupancy, dates, inclusions and owner unknown |
| Current offer/booking | unsupported | featured card uses telephone URI; no inspected enabled offer booking path |
| Collection quality | unsupported | no live-tour API observed across the hub and two destination pages |

`ghasedak24.com/robots.txt` returned 200 and declared its main and magazine
sitemap roots. The main index contains eight children; `sitemaps/tour.xml`
contains 37 destination routes. The magazine index contains four children.
Neither complete child graph was traversed, appropriate to this rejected
presentation scope. The bounded public scan found no clearly labelled terms
path. These observations grant no collection permission.

**Verdict: decline.** Do not build a Ghasedak24 active-tour crawler from the
observed telephone teaser/destination templates. Reconsider only if a public,
offer-owned search/detail endpoint exposes dated inventory, hotel/transport
associations, price basis, and an enabled booking/registration action.

## Verification closeout

CDP was available for all required observations. Own contexts were released.
No project runtime code or crawler was created, so the Python baseline suite was
not run. Strict OpenSpec validation is recorded after this evidence is added.

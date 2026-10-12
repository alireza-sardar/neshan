# Agency source quality and current-tour gate

Use this review **before** implementing or registering a new agency crawler. A high map rating, many tour URLs or rich descriptive prose does not establish suitability for the Tours search and booking experience. Audit the requested source scope through the existing operator Chrome/CDP session and record a dated, sanitized sample of each active listing, detail, schedule, price and booking template. Count examined/qualifying/unknown/rejected records per template; a bounded sample never establishes site-wide coverage.

## Primary seed inventory

The implementer must discover the source's primary tour listing/category entry points, even when the owner supplies only detail examples. Inspect homepage/navigation, published category/filter/pagination links and relevant requests through the required operator CDP observation. Record each sanitized seed URL, source label/scope, discovery provenance and capture time, membership selector/API, pagination/termination, overlaps and included/excluded/pending coverage. Follow evidenced parameters; sitemap/navigation candidates alone do not establish current offers. Account for unvisited or failed families explicitly and distinguish listing discovery from detail interpretation, normalization and current qualification. See [Dalahoo's three primary seeds](DALAHOO_CRAWLER.md#primary-discovery-seeds).

## Acceptance matrix

Record each cell as **evidenced**, **unsupported**, **ambiguous/conflicting** or **not applicable**, with source URL, capture time, section/row/text evidence and field ownership. Do not convert a missing field into a source default. A provider may be restricted to the templates that pass; decline it for the requested Tours scope if no representative current template passes all applicable gates.

| Gate | Minimum evidence for active Tours scope | Common false positive |
| --- | --- | --- |
| Product identity and discovery | Stable source tour/variant ID, bounded discoverable current listing, detail relationship and complete/partial pagination status | Sitemap or navigation links as active tours |
| Route | Explicit departure origin, destination/end and a complete source-published sequence of intermediate stops/stays in travel order; alternative origins remain separate offers | Title city, connecting airport or map proximity as a stop |
| Travel timing | Exact future year-qualified departure **or** working flexible-date selection with actual selectable travel timing; original calendar, duration days/nights and date ownership | Page update time, yearless teaser or “contact us” as a departure |
| Transport | Included/optional mode and leg/route ownership, with airline or train name only when stated; distinguish airport transfer from intercity travel | Generic “tourist vehicle” forced to bus; named airline used as a flight schedule |
| Accommodation | For overnight packages, hotel/stay name or explicit category, city, nights, stars/meal/room when offered, and variant/rate association; mark substitutions | Copying one hotel to all options, treating “or similar” as guaranteed |
| Price | Published amount, currency/unit, charge basis, traveler/room/occupancy scope, included/excluded costs and applicability to the same departure/hotel choice | Old starting price or mixed currencies used as a complete comparable package fare |
| Current offer | Fresh positive source listing plus matching future/flexible availability and enabled source booking path, without explicit closure | Reachable page, update timestamp, generic inquiry link or old archived membership |
| Collection quality | Directly observed DOM/traffic/API semantics; bounded requests, bytes, CPU/memory, pacing and resumable checkpoints | One successful page treated as complete site coverage |

A one-day trip has **not applicable** hotel/overnight fields. A source with only archived itineraries can still be retained as a research archive, but it does not pass the active Tours gate. Price and hotel filters must use facts owned by the same actual offer. Do not relax an app filter by inventing data for the source; either restrict the supported template or expose a separate, explicitly different product in a future approved change.

## Current versus historical decision

Apply a source-specific classifier during discovery and again after detail collection, recording both the evidence and the check time.

1. Recognize the primary-site tour card and its exact source/variant/origin. If markup, pagination or an upstream request is incomplete, record **unknown/partial**, preserve prior captures and certify no new current membership from the failed run.
2. Check positive timing and action evidence for that offer: a future year-qualified departure, a source-verified flexible booking control with selectable future travel timing, or an equivalent independently observed current package availability signal. The action must be enabled and relevant to the tour; a generic contact form is insufficient. A native upcoming filter may help but an empty result does not cancel independent qualifying future/flexible evidence.
3. Apply explicit negative overrides to the matching choice: sold out, cancelled, disabled booking, or all published fixed departures past. A stale or unreachable detail page without fresh positive evidence is **unknown/noncurrent**. A page's “updated” timestamp is never a departure or proof of inventory.
4. Skip routine detail refresh for clearly rejected cards when the listing gives enough evidence, while retaining their previous raw archive/checkpoints and rejection reason. Fetch a bounded detail only when the listing cannot safely classify it. Never erase prior evidence because a single filter returned empty or failed.
5. Publish only fresh positive current offers to current search/facets/detail. The existing Mini App requires `currently_offered`, `listing_checked_at`, `current_listing_urls` and a listing check no older than 24 hours. A published offer is **not** a confirmed seat, hotel or final party price; only a date/party-specific source response can establish that.

Report each record as `current_published`, `historical`, `unavailable` or `unknown`; separately record implementation readiness (`normalized`, `needs_implementation`, `needs_semantic_review`), with the source reason and observed time. Treat stale current evidence as noncurrent until a successful refresh. Make the agency's own evidence rules and freshness/retry behavior explicit in its OpenSpec design and fixture tests; do not copy Tahagasht's source selectors to another agency.

## Extracting facts from narrative pages

During development, the agent/LLM must **read the rendered page text**, not only look for tables or JSON. Identify authored sections, bullet lists, daily programs, captions and footnotes; annotate which tour, variant, departure, hotel or transport leg owns each claim. Build repeatable extraction rules from those observations and retain original text, group identity, selector/offset, capture time, uncertainty and conflicts. The recurring crawler should use bounded deterministic HTTP/HTML/API parsing where observed; a production LLM call per page requires its own explicit design and acceptance work.

A developer LLM must actively interpret the candidate, define fields and make a traceable decision; do not equate a parser rejection with source unavailability. Account for requested listings and distinct narrative programs, including unreviewed records. Review shared programs once where identical, while retaining each execution’s own dates/prices/origin/status. See the [Dalahoo regression and semantic review](DALAHOO_NARRATIVE_REVIEW.md).

For the supplied [Hipersia China example](https://www.hipersia.com/service/109102/%D8%AA%D9%88%D8%B1%20%DA%86%DB%8C%D9%86), the text explicitly supports **9 days/8 nights**, Beijing then Shanghai, **4 nights at MERCURE WANSHANG** and **4 nights at SAN WANT**, both stated as four-star hotels, and a numbered day program. It mentions Mahan round-trip flights and a tourist vehicle for transfers; the latter has no specific bus/car mode. “OR SAME” and the substitution clause make the hotel names provisional. The snippet does **not** establish an exact departure date, a published package price, a source-owned departure origin or live availability. `1403/12/02` is a page-update date. “Plus airfare” conflicts with the service list's flight inclusion, so airfare inclusion and complete price remain unresolved. The archived normalized China record likewise has no departure or price line. Its useful narrative facts do not pass the active Tours gate.

Test positive and negative prose variants: numbered versus unnumbered programs; repeated city/hotel names; alternative versus combined hotels; included versus optional services; unspecified vehicle type; substitutions; yearless or update dates; contradictory price inclusions; and changed headings/markup. Preserve every evidenced stop in order without adding flight connections. Assertions must verify field ownership and unknown/conflict states in persisted bundles, not just extracted strings.

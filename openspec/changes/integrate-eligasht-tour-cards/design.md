## Design

Start from `alibaba-crawler` and merge `eligasht-crawler` at the requested
commit. Resolve the two overlapping shared files by retaining the Alibaba
family/card and party-calculator behavior, then porting Eligasht's normalized
facts into the same option tables and renderer. Eligasht alternatives remain
linked to hotel + room + flight identity and are rendered from cached data;
there is no browser or agency request on a user click.

The preview catalog is assembled from read-only SQLite sources: the current
four-agency catalog, the kept Alibaba preview catalog/archive, and the
Eligasht run-8 archive. A new combined SQLite file is the only generated
catalog. Projection rebuild is bounded by SQLite batch reads and uses the
existing offer-search option indexes. Intermediate catalogs are deleted after
the final file is built.

Verification uses the attached operator Chrome only for the owned preview tab,
parked at the lower-left. Screenshots are taken at mobile size in both themes;
before each capture the check asserts
`document.documentElement.scrollWidth === document.documentElement.clientWidth`.
Network requests are recorded and any agency-origin request after initial
preview load fails the check. The check covers agency filtering, Eligasht
Istanbul/Kish/Mashhad option paths, Alibaba Istanbul and the Vietnam party
calculator.

Resource bounds: one local preview process, one CDP page, no source requests,
bounded screenshot actions, and SQLite projection reads in batches. Report
catalog counts, projection elapsed time/RSS where available, and the largest
option response size. This is a bounded preview, not a complete agency refresh.

The release path uses the production clock and 24-hour freshness checks. No
pinned preview clock, snapshot banner, preview-only endpoint or fixture clock
is included in the deployed integration.

The crawl scope is owner-approved across the agency site; `robots.txt` is not
a collection gate. The implementation still uses gentle pacing, bounded
concurrency and retained-response limits, and performs no login, booking or
payment actions.

### Detail semantics and cached-only interaction

The normalized integer duration is the sole source for product headlines;
projection and the shared formatter both canonicalize any source title suffix
before display. Eligasht flight alternatives are rendered with their signed
cached source delta and linked package total (`adultTotalPrice`, per two-person
booking), so the UI can say “+X تومان بیشتر — مجموع ۲ مسافر: Y” without
treating a flight-only amount as a package price.

All date, hotel, room, flight and party-price interactions remain offline:
the option endpoint reads the private projection only, and no agency request
is made after the preview loads. Vietnam and other fixed-party offers use the
cached per-traveler lines for the calculator; fixed two-adult package prices
show a total headline with an indicative per-person secondary label.

### Readability and package-price eligibility

Persian numerals are separated from adjacent prose with an em dash or comma;
the middle dot is reserved for non-numeric metadata joins where it cannot be
read as a zero. This applies to product titles, fact chips and flight rows.
Alternative-flight rows remain available in detail, but their source
delta/adult-flight amounts are excluded from package family minimums, price
sorting and card headlines. Only a normalized offer with a package-price
basis contributes to those aggregates.

When source-owned duration text and departure-owned duration disagree, the
detail header retains the source title's explicit duration while the selected
offer facts keep the dated duration. Cached Eligasht flight alternatives carry
both the signed delta and their per-booking package total; the UI renders both
without presenting a flight-only amount as a package.

Production detail rows use Persian digits, and source-owned hotel claims remain
fully visible in RTL detail rows without clipping or line truncation.


The option-browser hotel title is width-contained independently of its adjacent
controls: the flex/grid child has an explicit minimum width of zero, RTL
plaintext ordering, and unrestricted wrapping. Preview checks measure the
element and its container plus a range over the first glyph so a right-edge
clip cannot pass on DOM text alone. Group-tour source text of the form
“و N روز …” is displayed with the deterministic “N-1 شب” prefix while the
source string remains unchanged in the cached evidence.

### Phase 2 release boundary

The Eligasht flag remains off by default (`ELIGASHT_TOURS_ENABLED=1` is a
deployment decision). A rehearsal uses a SQLite backup copy of the production
catalog plus a private Eligasht scheduled-refresh generation, rebuilds the
offer-search projection on that copy, and verifies all six agency counts before
any deployment. The Mini App never calls Eligasht after initial load; dates,
rooms, flights, prices, availability and observed times come only from the
periodic crawler and cached projection.

The release retains the existing registry and refresh contracts, requires a
projection rebuild before enabling the flag, and has a rollback of removing
`ELIGASHT_TOURS_ENABLED` followed by the normal service restart. No production
catalog is opened writable during rehearsal.

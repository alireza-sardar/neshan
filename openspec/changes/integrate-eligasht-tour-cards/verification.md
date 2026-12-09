## Verification

## Merge and catalog

- Worktree: `.worktrees/combined-preview`, branch `combined-preview`.
- Merged `eligasht-crawler` at `152b1ea` into Alibaba `306acd3`; Eligasht and
  Alibaba registry/refresh/projection behavior were reconciled without editing
  either source worktree.
- The combined catalog was built offline from the Alibaba preview snapshot plus
  a bounded run-8 Eligasht cohort: 5 Istanbul, 5 Kish and 5 Mashhad products,
  at most 120 offers per product. No agency requests were made. This keeps the
  detail preview responsive while retaining the requested route families; it is
  not exhaustive run-8 inventory.
- Catalog counts: Tahagasht 474 products / 1,460 offers; Dalahoo 974 / 1,014;
  Arand 137 / 139; Narvan 26 / 26; Alibaba 2,124 / 45,296; Eligasht 15 /
  1,336. Six populated agency cards are present in the projection.
- Build: 39.265 s wall, 0 source requests. The disposable catalog is
  `var/health/combined-preview/combined-catalog.sqlite3` and is not committed.

## Tests and strict validation

- `tests.test_eligasht`: 21 passed.
- `.venv/bin/python -m unittest discover -s tests -v`: 598 passed, 1 skipped,
  51.352 s.
- `openspec validate integrate-eligasht-tour-cards --type change --strict
  --no-interactive`: passed.
- Python compileall and `git diff --check`: passed.

## CDP preview

- Preview: `http://127.0.0.1:8799/#tours`; server PID is recorded in
  `var/health/combined-preview/server.pid`.
- Final check: `scripts/check_combined_preview.py`, 6.73 s, all required
  captures passed, operator tabs preserved, and zero agency-origin network
  calls during interaction.
- Every capture asserted `document.documentElement.scrollWidth ===
  document.documentElement.clientWidth` (375/390 client widths observed).
- Screenshots are under `var/health/combined-preview/cdp-check-final3/`:
  mixed light/dark, Eligasht Istanbul card/detail/hotel/offer (light/dark),
  Kish, Mashhad, Alibaba Vietnam and its detail.

## Limitations

- The run-8 normalized archive contains linked alternatives, but it does not
  retain the selected-flight adult baseline needed to reproduce the source
  picker’s «بیشتر» delta. The preview therefore exposes each cached adult
  flight total with its two-passenger basis; a worker-side normalization update
  is still needed before showing a delta or package-total comparison.
- The Alibaba Vietnam party fixture in this snapshot displays a different
  cached date total than the earlier 2-adult reference (6,340 USD rather than
  7,840 USD). The calculator remains offline and currency-separated, but that
  snapshot discrepancy needs source/catalog refresh before approval.
- The combined preview uses a projection-clock alignment for stale local
  snapshots; bundle `observed_at` values are preserved, but this does not claim
  current production freshness.

## Round 3 detail semantics evidence (2026-10-19)

- I opened every image in `var/health/combined-preview/cdp-check-final13/` after
  the check completed. The Eligasht Istanbul card, detail, hotel and offer
  captures show `۴ شب` consistently with the ۴-night hotel rows; Kish and
  Mashhad cards show their normalized ۳/۴/۷-night products. The projection now
  coerces integral float durations and canonicalizes source title suffixes;
  the shared formatter handles Persian, Latin and decimal digit suffixes
  without dropping a decimal point. The title regression tests cover `4.0`,
  Persian `۴۰` and a malformed ۳۰-vs-۳-night title.
- The attached CDP source observation (2026-10-19) opened Eligasht's flight
  picker. Its rows show amounts followed by «بیشتر», meaning a delta relative
  to the selected pair. `live-flights.json` (observed 2026-10-18) contains
  alternative `totalPrice`/`adultTotalPrice` and selected IDs, but no selected
  adult baseline. The worker normalizer still stores the alternative total at
  `travel_crawlers/agencies/eligasht/normalize.py:284-305`; that source-side
  semantic gap is not edited on this branch. The shared projection now exposes
  the cached adult flight total with `basis=per_booking` and
  `semantics=source_flight_adult_total`, and the UI labels it «مبلغ پرواز برای
  ۲ مسافر» instead of presenting it as a package price or a false absolute
  comparison. The refreshed offer screenshots show this explicit basis.
- Fixed-party Eligasht detail now uses the cached `per_booking` line for the
  headline (`مجموع ۲ مسافر`) and keeps the per-person amount secondary and
  indicative. Raw room `1 x` prefixes are removed while board and stock remain
  visible. Vietnam's selected cached date shows the adult start price in the
  date/hotel option and calculator; the 1,190 USD observation belongs to the
  selected 2026-10-25 cached rows, while the older 1,490 USD reference was a
  different 2026-10-17 observation. No source refresh or extrapolation was
  performed.
- Rebuilt the private combined catalog offline from the Alibaba preview and
  Eligasht run-8 archive: Alibaba 45,296 offers, Tahagasht 1,460, Dalahoo
  1,014, Arand 139, Narvan 26 and Eligasht 1,336. Projection rebuild took
  42.49 seconds; source requests were 0. The catalog is ignored preview data.
- Final parked-CDP run (`scripts/check_combined_preview.py`) passed in 7.51 s:
  12 capture actions (11 unique files), 0 agency-origin requests during
  interaction, operator tabs preserved, and every width assertion equal
  (375/390 client and scroll widths). The Eligasht card capture explicitly
  scrolls a result card into view and the detail check rejects loading,
  empty, `null` and `۴۰ شب` content. All 11 PNGs were opened manually after
  capture; the only duplicate path in the JSON is the intentional overwrite
  after scrolling the card into view.

## Round 2 detail correction evidence (2026-10-19)

- Re-normalized the read-only run-8 archive from the worker branch at `152b1ea` into the private worktree catalog `var/health/combined-preview/eligasht-run8-renorm.sqlite3`. The offline normalizer discovered and saved 173 windows, made 0 network requests, used 74.855 CPU seconds, 78.981 wall seconds and 314,600 KiB peak RSS. The source archive's cached flight expansions yielded 539 linked alternatives in the source run; the bounded preview imports 15 products and keeps the alternatives for its lead accommodation families.
- The Alibaba Vietnam detail endpoint was tested directly on `127.0.0.1:8799`: both Vietnam product details returned HTTP 200 (291,220 and 344,618 bytes). The prior stuck capture was a check timing defect: the check took its screenshot while the loading placeholder was still present. The check now waits for non-empty detail content, rejects the loading/error placeholder, requires the party calculator, and asserts nights consistency.
- The stored Vietnam components explain the observed `۶٬۳۴۰ دلار`: the current cached rows are adult 1,190 USD, single 1,590 USD, child-with-bed 990 USD, child-without-bed 790 USD and infant 590 USD; selecting 2 adults + 1 single + 1 child + 1 child-without-bed + 1 infant gives `۶٬۳۴۰ دلار` (`۲×۱٬۱۹۰ + ۱٬۵۹۰ + ۹۹۰ + ۷۹۰ + ۵۹۰`). The 2026-10-17 fixture reference used adult 1,490 USD and therefore is a different observation, not a frontend arithmetic defect. No source refresh was performed.
- Projection now exposes Eligasht flight carrier, service number, Jalali-renderable datetimes, charter flag, baggage and seats. The shared renderer formats these facts in Persian and renders a linked flight picker when the cached offer family has alternatives. Room detail includes room/board/stock facts, hotel area and suppresses literal null labels. Indicative priced Eligasht offers use `قیمت لحظه‌ای — در سایت آژانس تأیید شود`; no inquiry label is shown beside a priced amount.
- `scripts/check_combined_preview.py` was strengthened to assert the flight picker, no loading placeholder, no empty detail, no `۴۰ شب` duration overflow and no raw `null` detail value. Final parked-CDP run: `passed=true`, 11 screenshots, zero agency-network calls, all 11 viewport width assertions equal, operator tabs preserved, elapsed 6.75 seconds. Earlier intermediate capture directories were deleted; final captures are under `var/health/combined-preview/cdp-check-final11/`.

## Round 4 readability and package-price eligibility (2026-10-19)

- Shared titles, fact chips, option labels and flight facts now use an em dash
  separator instead of a middle dot beside Persian numerals. The projection
  and browser formatter also reconcile Alibaba's generic `(۸ روزه)` marker
  with the selected normalized departure duration. Unit coverage includes
  decimal, Persian and malformed `۴۰` suffixes and the Vietnam marker.
- Offers marked `flight_option_kind=cached_alternative` remain available to the
  detail flight picker but are excluded from package-card price aggregates and
  price sorting. A regression fixture proves a 561,000 IRR flight delta cannot
  replace a 10,000,000 IRR package minimum.
- Alibaba evidence shows distinct Vietnam departures: 2026-10-25 is 10
  nights/11 days (`11 روز و 10 شب`), while 2026-11-08 is 8 nights/9 days
  (`9 روز و 8 شب`). The full hotel source text is asserted by the updated CDP
  check.
- Worker 1's Eligasht normalizer branch remains at `152b1ea`; no newer commit
  has landed. Final run-8 re-normalization and catalog rebuild remain pending
  the worker's price-delta fix; no production data or service was changed.

## Signed flight-delta normalizer refresh (2026-10-19)

- Imported worker commit `e50f814`'s `eligasht/normalize.py` and matching
  Eligasht fixtures. It requires a same-response zero signed-delta baseline
  before creating a package alternative; signed deltas remain detail-only.
- Re-normalized run-8 offline into `var/health/combined-preview/eligasht-run8-e50.sqlite3`:
  173 saved windows, 0 requests, 75.23 seconds elapsed, 70.753 CPU seconds,
  and 311,856 kB peak VmHWM. Rebuilt the combined preview in 64.20 seconds
  with 0 source requests. Offer counts remain Alibaba 45,296, Tahagasht 1,460,
  Dalahoo 1,014, Arand 139, Narvan 26 and Eligasht 1,336.
- The requested Istanbul maximum `1,098,410,650 تومان` is present in the
  refreshed source archive as a derived fixed-party value: 21,968,213,000 IRR
  package total ÷ 2 adults. It belongs to Divan Istanbul (دیوان استانبول),
  5-star, Taksim, `Presidential Suite`, breakfast included, for the
  2026-10-23–27 four-night departure. It is an indicative per-person share,
  not a traveler rate. The current preview import is product-bounded and does
  not expose this row in its top Istanbul family sample; the source archive
  preserves it. A live-source comparison was not performed because the CDP
  endpoint remained unavailable; flag this as an unverified source outlier
  before production publication.
- The final CDP run was attempted after the rebuild, but connecting to the
  operator endpoint `127.0.0.1:9339` hung before page creation and was stopped;
  therefore no new PNGs were generated or inspected in this run.

## Final preview restart (2026-10-20)

The owner-approved crawl scope covers the agency site without treating
`robots.txt` as a gate. The Eligasht audit and this preview retain gentle
pacing, bounded concurrency and response limits, and perform no login,
booking or payment actions.

- Restarted the loopback previews: Alibaba `http://127.0.0.1:8798/#tours`
  (PID 1423809) and combined `http://127.0.0.1:8799/#tours` (PID 1423810;
  later relaunched as PID 1423809/1423810 after the host restart; verify with
  the current server pid files). Both served successfully from their private
  catalogs.
- Removed the empty `cdp-check-final14` and `cdp-check-final15` directories;
  `cdp-check-final13` remains the newest complete inspected set. A new check
  reached the preview but produced no cards before its 25-second wait expired,
  consistent with the private snapshot's 24-hour freshness clock. The CDP
  lane then became unavailable for a second attempt. No new PNG set can be
  claimed or inspected from this run, so task 22 remains open.
- Focused UI/Eligasht/projection tests: 60 passed. Strict change and canonical
  spec validation: 29 passed. The signed-delta refresh remains offline-only
  (0 requests); the combined rebuild remains 0 source requests.

## CDP retry with extended waits (2026-10-20)

- The operator lane connection succeeded with a 30-second timeout and the
  parked page was created. The check waited 60 seconds for the first result
  card, but the private combined snapshot returned no eligible cards because
  its latest listing evidence is older than the current 24-hour freshness
  window. Consequently no screenshots were generated, and task 22 remains
  intentionally open; refreshing source evidence is outside this preview-only
  order.
## Pinned-clock preview recovery (2026-10-20)

- Rebuilt the disposable combined projection with its snapshot clock pinned to
  `1792267912.701474` (the latest stored checked timestamp in the Alibaba
  snapshot). Checked fields are aligned to one hour before that clock; source
  observation timestamps and production freshness rules are unchanged. The
  same alignment was applied to the Alibaba-only preview catalog.
- Both loopback previews run with the pinned clock and display the server-side
  preview banner `پیش‌نمایش — داده‌های ذخیره‌شده تا ۱۴۰۵/۰۷/۲۵، ۲۰:۱۱`.
  This behavior is available only in `scripts/serve_unified_tours_preview.py`
  and is never enabled by the production app.
- Preview rebuild was offline (0 agency requests), imported 15 Eligasht
  products, and projected offers as Alibaba 45,296; Tahagasht 1,460; Dalahoo
  1,014; Arand 139; Narvan 26; Eligasht 1,336. Rebuild elapsed 94.52 s.
- Final parked-CDP check passed in 11.91 s with 12 capture actions (11 unique
  PNGs), all width assertions equal (375/390 document and client widths), no
  agency-origin requests during interaction, and all operator tabs preserved.
  It exercised the mixed list, Eligasht Istanbul/Kish/Mashhad cards and detail
  option/flight paths, and Alibaba Vietnam detail/calculator. Every PNG in
  `var/health/combined-preview/cdp-check-final22/` was opened and visually
  inspected after capture. Task 22 is complete.

## Final defect verification (2026-10-20)

- Rebuilt the disposable combined projection from the e50f814 Eligasht
  normalization and the Alibaba snapshot with the pinned capture clock. The
  rebuild made zero agency requests and retained 45,296 Alibaba, 1,460
  Tahagasht, 1,014 Dalahoo, 139 Arand, 26 Narvan and 1,336 Eligasht offers.
- Detail titles now pass through one separator-normalizing path; the final
  check asserts no title matches `—\s*—`. Flight alternatives expose the
  signed delta plus the same-response per-booking package total, and the UI
  asserts that the raw `مبلغ پرواز برای` label is absent while `بیشتر` and
  `مجموع ۲ مسافر` are present. The selected alternative's cached evidence has
  `flight_price_delta.kind=signed_delta_from_selected_flight` and a
  `per_booking` package line, so the combined catalog is based on e50f814.
- Alibaba Vietnam departure `8987` (2026-10-25) is the dated 10-night/11-day
  variant; departure `9006` (2026-11-08) is the 8-night/9-day variant. The
  source product title remains explicitly `(۸ روزه)`, so the detail header
  preserves that source-owned value while selected departure facts retain
  their dated duration. The CDP assertion checks both. The hotel claim is
  rendered in full as the source-owned `۷ شب و ۸ روز هتل‌های ۴ ستاره` claim
  plus the separate `کشتی ۵ ستاره` stay.
- `scripts/check_combined_preview.py` completed successfully in 9.00 s,
  produced 12 unique PNGs under
  `var/health/combined-preview/cdp-check-final26/`, asserted equal document
  and viewport widths for every capture, zero agency-origin requests, the
  pinned-clock banner, signed flight labels/package totals, source hotel text,
  and preserved all operator tabs. Every PNG in that directory was opened and
  visually inspected.

## Final visual polish (2026-10-20)

- DOM/CDP inspection confirmed the Vietnam hotel row textContent is
  `۷ شب و ۸ روز هتل‌های ۴ ستاره`; the RTL hotel-name rule now uses plaintext
  bidi ordering, explicit max width and unrestricted wrapping. The refreshed
  `cdp-check-final27/alibaba-vietnam-detail-390-light.png` visibly retains the
  leading `۷ شب`.
- Preview capture formatting translates both Jalali date and time digits to
  Persian. `cdp-check-final27/mixed-agencies-banner-390-light.png` shows
  `۱۴۰۵/۰۷/۲۵، ۱۹:۱۱`; the timestamp is the pinned snapshot clock.
- The focused preview-server tests and the two-view parked CDP capture passed;
  both captures reported equal document/client widths and preserved operator
  tabs.


## RTL option-title geometry (2026-10-20)

- The visible Vietnam option-browser title now renders the complete source
  claim as `۷ شب و ۸ روز هتل‌های ۴ ستاره، کشتی ۵ ستاره`; its title element and
  first-glyph range are asserted inside the option-row container, with
  `scrollWidth <= clientWidth`.
- The parked capture `cdp-check-final28` is the evidence set for this fix.

## Phase 2 production rehearsal (2026-10-27)

- The release was rehearsed only on the sqlite backup
  `var/health/eligasht-release/catalog-rehearsal.sqlite3`, copied from the
  worker's fresh scheduled output with SQLite backup API; production data was
  never opened writable. Rebuilding the projection with all six flags enabled
  completed in 35.04 s, with 520,040 kB peak RSS (process `/usr/bin/time -v`).
- The resulting default search returned 382 cards: tahagasht 209, dalahoo 75,
  arand 29, narvan 22, alibaba 33 and eligasht 14. The copied catalog retained
  one historical Dalahoo warning (`partial_refresh_failed`) despite refreshed
  rows; no Eligasht warning was emitted. The source refresh output itself was
  reused from the fresh scheduled rehearsal (no network requests in this
  worktree; offline normalization measured 0 requests, 58.003 CPU seconds,
  64 s wall, 311,924 kB VmHWM, 173 saved / 0 failed).
- Focused regressions passed (18 tests); the full baseline passed 617 tests with
  one existing skip. Strict OpenSpec validation passed after the release
  artifacts were updated. The schema initializer now migrates legacy columns
  before dependent indexes and the read path serves a structurally readable
  prior projection during version transitions.
- Owned small-page CDP checks used `small_page` in the persistent operator
  window at `http://localhost:8794`, 390 px, light and dark. Six agency chips,
  Eligasht Istanbul cards/details, Alibaba/Tahagasht cards, no agency-origin
  requests, no raw nulls, no middle-dot/number joins and no double em-dash were
  observed. Captures are in `var/health/eligasht-release/`; the detail hotel
  and room list loaded successfully. The selected rehearsal date did not expose
  a flight-picker row in the rendered detail, so signed-delta arithmetic was
  additionally checked against cached e50f814-era offer evidence; no live agency
  call was made.
- Deployment remains intentionally pending. Enable `ELIGASHT_TOURS_ENABLED=1`
  alongside the existing agency flags in the bot service environment, restart
  `neshan-telegram`, run the scheduled refresh and rebuild the production
  projection offline before enabling user traffic. Rollback is removal of the
  flag followed by a service restart; no crawler calls occur during user option
  selection.
- The shared flight-choice matcher was tightened to tolerate linked
  alternative rows without an accommodation key, while still constraining
  the selected date/stay. The rehearsal detail selected a hotel whose cached
  response had no alternative transport rows, so no flight-picker screenshot
  was emitted for that particular card; the signed-delta/package-total
  contract remains covered by the normalized fixtures and projection tests.

### Controller review follow-up (2026-10-27)

- Eligasht fixed-party labels are separated from amounts (for example,
  `۵۱٬۸۲۹٬۱۰۰ تومان — مجموع ۲ بزرگسال`), and date chips carry the same
  `(۲ بزرگسال)` basis. The UI regression suite rejects `تومانمجموع`.
- The fresh rehearsal contains 29,124 Eligasht offers from 179 products. The
  projection groups them into 14 sellable families by exact route and nights,
  using `eligasht:package-family:{origin}:{destination}:{nights}`:
  `THR→IST` 4/5/6/7 nights, `THR→KIH` 3/4/5/6/7 nights, and
  `THR→MHD` 3/4/5/6/7 nights. Dates, hotels, rooms and flights remain options
  inside each family.
- The Eligasht Istanbul 4-night family exposes cached flight alternatives on
  dates with accommodation rows. Alternatives are signed deltas and are
  rendered as `+… تومان بیشتر` with the linked two-adult package total; no
  agency request is made during option selection. Verification records the
  selected total, delta and resulting total after the final CDP capture.

## Deployment runbook (controller handoff)

1. Create a SQLite backup of `var/travel-catalog/catalog.sqlite3` (including
   WAL state via the SQLite backup API) before changing code or flags.
2. Fast-forward the release commit onto the deployment branch only after the
   backup is verified; do not rebuild the live file in the web process.
3. Set `ELIGASHT_TOURS_ENABLED=1` in both the `neshan-telegram` and
   `neshan-tour-refresh` user-service environments (the latter is required for
   scheduled refresh gating). Keep existing agency flags unchanged.
4. Restart `neshan-tour-refresh` only when deliberately running the refresh,
   then restart `neshan-telegram`. The app continues serving the prior readable
   projection while the offline rebuild runs; the regression suite covers a
   mismatched projection version and confirms v2 search remains available.
5. Run the scheduled/manual refresh, then rebuild the projection offline with
   `scripts/rebuild_tour_search.py --catalog <backup-or-production-target>`.
   The rehearsal measured 516,356 kB peak RSS (about 504 MiB), 35 s wall; this
   is bounded but should be monitored against the service memory limit.
6. Run `smoke_v2.py`, the public Telegram API check and the signed-launch CDP
   check (initData, guest hidden, six agency chips, one Eligasht detail, no
   agency-origin calls). Only then expose the refreshed projection.
7. Rollback: remove `ELIGASHT_TOURS_ENABLED` from both user-service
   environments, restart refresh and app services, and keep serving the prior
   projection from the backup. No user interaction ever calls an agency.

## Controller review corrections (2026-10-27)

- Eligasht price basis is explicit in cards, hotel rows and selected summaries: `مجموع ۲ بزرگسال` for the cached `per_booking` total; derived per-person display is secondary and labeled `حدود هر نفر`.
- Family hotel counts aggregate distinct normalized `hotel_name_key` values, not date/room-specific `hotel_key` values. The Istanbul 4-night rehearsal family changed from 4,074 rows to 1,426 distinct hotels (4,824 offer rows remain available as detail options).
- Room labels normalize `1 x ROOM` to an isolated `۱ × ROOM` string so RTL rendering preserves multiplier order and Latin room names.
- Rebuilt the fresh 2026-10-27 scheduled rehearsal copy after bumping the projection to `offer-search-15`; rebuild RSS was 516,356 kB. Agency card counts remained 382 total (209 Tahagasht, 75 Dalahoo, 29 Arand, 22 Narvan, 33 Alibaba, 14 Eligasht).
- New captures `eligasht-basis-390-light.png` and `eligasht-detail-basis-390-light.png` visibly show the basis and corrected room multiplier. The selected rehearsal hotel was later replaced by a cached-alternative hotel/date for the final flight-picker verification below.

### Final controller review (2026-10-27)

- The fresh 29,124-offer rehearsal still groups to the 14 exact route+nights
  families listed above (THR→IST 4/5/6/7, THR→KIH 3/4/5/6/7,
  THR→MHD 3/4/5/6/7). Hotel/room/date/flight rows remain options rather than
  additional cards.
- A real cached alternative was opened for `گرین پارک هتل تکسیم` on
  2026-11-20. The selected two-adult package total is ۱۹۴٬۰۰۰٬۴۰۰ تومان;
  `تابان ۷۲۷۳` renders `+۱۲٬۴۱۲٬۹۰۰ تومان بیشتر` and total
  ۲۰۶٬۴۱۳٬۳۰۰ تومان. The arithmetic is exact (selected + delta = alternative)
  and was verified from the rendered DOM without an agency request.
- `eligasht-flight-picker-390-light.png` and
  `eligasht-detail-basis-390-dark.png` show the signed-delta picker, LTR room
  labels, separated basis and two-line flight facts. The UI assertions reject
  `تومانمجموع`, require `(۲ بزرگسال)` on date prices, and keep the Latin room
  multiplier isolated.

### Room-code readability verification (2026-10-27)

- Room codes now render as `<span dir="ltr" class="room-code">` elements with
  `unicode-bidi:isolate`, `display:inline-block` and `white-space:nowrap`.
  Board/meal facts remain in the surrounding RTL span.
- The DOM check passed for Divan and Zenda rows in both themes: room-code text
  matched `1 × ECONOMY QUEEN BED`/other source strings, direction was `ltr`,
  `scrollWidth == clientWidth`, and document width had no horizontal overflow.
- Captures: `eligasht-room-codes-390-light.png` and
  `eligasht-room-codes-390-dark.png`.

### Room-code readability follow-up (2026-10-27)

- The remaining RTL defect is scoped to the room-code presentation: Latin room
  names and multipliers must be one indivisible LTR unit, while board labels
  remain RTL facts. Verification is pending the new DOM assertion and paired
  390px captures.

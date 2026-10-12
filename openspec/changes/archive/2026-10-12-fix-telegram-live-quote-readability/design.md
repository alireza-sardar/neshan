## Context and observed causes

On 12 October 2026 an owned anonymous context attached to the existing operator Chrome inspected Istanbul tour cards, initiated the native dated flight/hotel search, and captured public flight datetime fields and rendered times. A separate bounded anonymous HTTP quote for 14–17 October, two adults/one room, returned 20 capped flight choices and 30 capped room offers (partial/truncated). That public result was replayed through an isolated local authenticated test app; screenshots at 390/1280 show raw ISO times broken/reordered and an ordinal `.1` attached to the English room name.

Causes: the renderer joins raw ISO strings into RTL paragraphs/options without isolating fields; expiry formatting defaults to browser timezone; unranked rooms use an ordered list; room text joins mixed scripts without isolation. The global list direction is RTL, but that alone cannot isolate English names/numbers. Source room occurrences have no public instance identifier; repeated descriptions can mean distinct allocated rooms, so blind deduplication would change semantics.

## Goals and preserved contracts

Readable Persian Jalali dates, 24-hour clocks, exact directional routes, non-ranked room descriptions and safe missing-value handling. Preserve the complete authenticated quote requirement and all existing scenarios, source airport/code identity, segment order, date/party selection, price arithmetic, confirmation, partial/error states and API contract. No backend/provider or deployed service changes; no private deployment identity/credentials read.

## Decisions

1. One quote-specific datetime helper validates ISO civil components before formatting with `fa-IR-u-ca-persian`, Persian digits and `hourCycle: h23`. Flight strings are rendered as source wall-clock values: the source API has no offset and native DOM displays exactly the same hours. Use UTC only as a neutral calendar-formatting container, never interpret those strings as UTC instants or apply a browser/Tehran shift. Label flight times as source times with unspecified timezone; this observation does not establish a universal airport timezone contract. If a source offset exists, preserve its wall-clock value and show the explicit offset. For UTC/offset-bearing observation expiry, convert the instant to `Asia/Tehran` and label Tehran. Date-only quote query dates also use the neutral UTC calendar container: the first timezone comparison exposed that the shared `dateText` helper shifted these dates to the following day in Pacific/Kiritimati. Scope this correction to quote facts through an explicit date-only formatter mode. Invalid/missing strings are omitted, never echoed verbatim. Browser-default conversion was rejected because it changes source hours.
2. Render flight direction/carrier/number, airport route and departure/arrival as structured rows. Use DOM `bdi` for each independently meaningful fragment, LTR for codes/clocks and RTL for the route container with a left arrow from the right-hand origin toward the left-hand destination. Preserve leg order. Select labels use Unicode FSI/LRI/RLI with PDI, since options cannot contain HTML; apply the same datetime helper there and to expiry.
3. Rooms use a scoped unordered list with logical padding and normal whitespace. Group identical nonempty `(name, meal)` facts within one offer and display their occurrence count (e.g. `۲ اتاق`), retaining booked-room cardinality. Distinct descriptions/meals remain separate and identical rooms in separate offers never merge. Empty facts create no list item. This consolidation is presentation only, with no mutation of response/allocation/prices. Avoid global list/dedup changes that could affect itineraries.
4. Extend the existing attached-CDP local UI check with deterministic rendering cases and replay input. Use synthetic test signing credentials only, never deployment credentials. The live public result is private diagnostic evidence under `var/health/quote-readability/`; no opaque search IDs or source contexts retained. Before/after use this same replay; deterministic fixture assertions add missing/invalid times, explicit offsets, midnight, two equivalent room occurrences and mixed scripts. Exercise different browser zones to catch implicit conversion.

## Resources and verification

No recurring collection change or browser runtime dependency. UI rendering uses existing capped results (20 flights/30 offers), small per-offer maps, no new queue/cache/timer. Source HTTP investigation is two requests with one pooled connection, existing 0.8-second pacing, 8 MB per response, no POST retries. CDP uses the shared lane, one owned anonymous source context with search popup and one owned local preview context sequentially; preserves all operator targets. Report source request/byte/CPU/elapsed/VmHWM metrics separately from browser/test workloads, which exclude shared Chrome memory.

Required verification: relevant quote/API/UI tests, attached local UI check, before/after images inspected at 390/1280, timezone independence, full baseline, strict change validation and normal archive/canonical validation. This bounded sample is not an all-tour inventory audit.

## Risks and release

Offset-free source times do not prove an airport timezone → retain civil time and explicitly state the limitation. Identical room descriptions may correspond to multiple booked rooms → show their multiplicity rather than silently discard them. Native option labels are single line → full selected flight facts remain readable in cards.

No deploy/push/restart command will run. Asset files are served directly from this checkout by the existing service, so source edits can become visible on subsequent asset fetches without a restart; this is an existing hosting property, not a controlled release operation. Report it to the controller. The existing controlled command is `.venv/bin/python scripts/deploy_telegram_tours.py --max-wait 2400`; rollback reverts only these frontend changes after controller approval.

## Open questions

None blocking; source timezone remains explicitly unspecified rather than guessed.

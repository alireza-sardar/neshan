## Context

On 2026-10-13 the operator Chrome page for Arand execution 9203 showed a `#tb_hotel` group labelled «سفر گروهی کنیا 5 ستاره», four USD room rates, and three named hotels with cities and two nights each. A separate `.tourtable` group labelled ECO showed four other USD room rates and three different hotels, but no individual city/night cells. The same page described about 205,000,000 toman as **airfare** and 45 USD visa paid by the traveler. The bounded seven-page current foreign cohort (9203, 9205, 9107, 9206–9209) uses one primary table each; 9203, 9207 and 9208 also include ECO. The Oman table has a nonprice child «امکان ثبت نام نیست» cell. Browser traffic for these navigations requested the detail HTML itself with no observed price API. Existing capture retained only flat section text, while normalization used generic reviewed city placeholders and one mixed price. Its preview detail renders all hotels without selected-offer ownership.

## Goals / Non-Goals

**Goals:** Preserve source group→room rate→hotel relationships, separate additional costs, and render the selected group's data in the isolated preview. Apply the same source rules to the bounded affected foreign-execution cohort.

**Non-Goals:** Booking, live inventory, FX conversion, inferring missing ECO hotel cities/nights, publishing Arand in the deployed app, or a full-site crawl.

## Decisions

1. Extract public semantic text from `#tb_hotel` and `.tourtable table` into bounded structured groups. Retain heading/type, row/column labels, rate or explicit unavailable text, hotel names, city and nights plus selectors. Do not retain third-party/tracking links. Reject ambiguous table shapes rather than attach a rate by position alone. Version source capture.
2. Create one accommodation option and offer for each reviewed group. The group owns its stay items and room-category `PriceLine`s. Double adult per-person is the base search rate only when evidenced; single/extra/child remain detail alternatives. An explicit «امکان ثبت نام نیست» category gets an unavailable component with its source wording and no amount; it cannot become the adult base. A hotel group without individual city/nights keeps them null. Prefer named structured stays over generic review placeholders for affected pages. Version normalization.
3. Treat separately described airfare and visa as typed, unconverted price components, excluded from the package base. Approximate airfare stays approximate; total completeness is partial and foreign-currency base has no comparable IRR amount. A source amount marked «از» remains `from`. The visa can be stated in the header or the authored `.some` prose: 9208 lacks it in the header but explicitly says «مبلغ 45 دلار ویزای کنیا به عهده مسافر» in that section. Parse this exact labelled claim, not adjacent personal-spending advice; record the selector. Do not add components without a text match in the same execution.
4. Add a generic source-backed offer label to v2 facts and use existing detail offer/published-offer accommodation IDs, price lines and components for the common selected-offer renderer. Show a rate table and extra costs only for the current choice. Keep short numeric ranges in Persian rate labels inside an LTR bidi isolate so a `۲~۴` age range retains its source order in RTL. All agency-specific parsing remains in the Arand package; no Arand UI branch.
5. Use the existing anonymous bounded HTTP collector for recurring capture. CDP is observation only. Recapture only the seven currently eligible foreign Arand execution IDs into the **private** preview archive and normalize into the **private** catalog. Rebuild the private v2 projection offline after a writer/reader version bump. The deployed service and shared catalog are never written.

## Risks / Trade-offs

- [Manually authored tables vary] → Fixture and CDP-check each distinct template; quarantine ambiguous groups rather than fabricate rate ownership.
- [An old capture lacks structured groups] → Versioned recapture/normalization; affected foreign pages without reviewed group data cannot keep a misleading generic offer.
- [Airfare changes independently] → Keep the source's estimate, observation time and approximate status; never imply a live quote.
- [Existing UI detail shape has union hotels] → Select via the offer's accommodation ID and keep a backward-compatible fallback only where the detail truly has one group.

## Migration Plan

Private preview only: bounded recapture, force normalize seven eligible foreign pages, rebuild preview projection, restart only the loopback preview runner, compare search/detail and screenshots. For a later approved deploy, land reader/writer together, recapture affected source observations and re-normalize before rebuilding the shared projection. Roll back the preview branch/catalog copy if verification fails.

## Open Questions

No additional authored table layout appeared in this seven-page cohort. Other historical or newly listed executions remain outside this bounded observation and need qualification before publication.

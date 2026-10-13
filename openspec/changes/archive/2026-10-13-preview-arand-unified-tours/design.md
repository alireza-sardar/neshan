## Context

The Arand crawler already uses the shared ABC and a bounded HTTP collector. The 13 October source audit observed category cards, detail schedule/prices, ordered day programs and enabled registration controls through the operator CDP session; anonymous HTTP matched the sampled DOM. A private catalog contains 37 qualified fixed executions from 118 listed details. This change interprets those existing bundles for the unified v2 projection, and will compare representative preview facts with that dated source evidence. No recurring crawl or source request is needed to build the preview.

## Goals / Non-Goals

**Goals:** A reviewable, agency-neutral Arand Tours preview with honest offer fields, filter congruence, UI evidence and measured search resources.

**Non-goals:** Production enablement, deployment, shared-catalog mutation, live inventory/quote, a full review of 843 sitemap-only candidates, or inferred geography.

## Decisions

1. **Isolated branch and catalog.** Work in `.worktrees/arand-unified-preview` and gate Arand's Tours registration with `ARAND_TOURS_PREVIEW=1` (off by default). Copy the shared catalog with SQLite backup into a private generated preview path, import the Arand bundles one at a time and rebuild its v2 index offline under that environment. Run `serve_unified_tours_preview.py` on a separate loopback port with a disposable session under the same environment. The app's existing v2 flag is true only in that local runner.
2. **Agency-owned facts.** Add `agencies/arand/search_facts.py` and point Arand's registry metadata at it. Use the common projection/reader/UI without slug branches. `origin_city` returns no guessed address mapping; explicit `Location.city` can resolve through the reviewed shared gazetteer. A day trip requires explicit one day and zero nights; a multi-day fixed execution requires reviewed group evidence; otherwise `other`. Capability levels reflect partial geography, price, stays and transport, exact fixed dates for qualified offers, no meal-plan or live quote support.
3. **Mixed price semantics.** The existing Arand normalizer calls its separately advertised IRR/USD/EUR parts `included_in_displayed_total`, which makes the common projection discard them as duplicate totals. They are individual displayed components, so set that flag false in Arand normalization and re-normalize only the private Arand archive. Move separately stated visa into offer-level extras so it cannot inflate the base. The common projector currently omits known mandatory extras from `additional_costs`; include those generically. Multiple currencies prevent `per_person_irr` and the `from`/partial kind remains. This changes stored projection facts, so bump reader/writer `offer-search-5` together and rebuild only the private preview catalog. A later production rollout needs its own matching rebuild.
4. **Geography.** Resolve only exact reviewed place aliases. Arand explicitly prints destination province or country in `#glance_tour`; expose those as evidenced `visited_regions`, separate from ordered stops. The observed exact phrase `اردبیل گیلان` maps to the two named provinces; ambiguous `خراسان` stays unresolved. Keep unresolved stops in original order and report counts. Do not add broad inferred places merely to improve the picker.
   Arand's explicit half-day label occupies one calendar day with zero overnights; preserve its original fractional wording in the bundle while using the shared day-trip bucket.
5. **Preview checks.** Verify meta, places, strict/relaxed origin/destination/price filtering, detail and v1, plus zero agency-specific code in the unified UI. Use one owned operator Chrome tab for 390 px light/dark screenshots if the CDP lane is available. No booking submission. Benchmark on the private catalog; bounds remain one SQLite worker, 16 admitted requests, 2-second SQL timeout, max 50 page results and 32/4 MiB cache. Offline import is sequential and retains one bundle at a time; browser checks use one owned tab.

## Risks / Trade-offs

- **Freshness expires after 24 hours:** The preview may become empty without a bounded fresh capture. Record the timestamp and do not weaken eligibility; recapture requires its own observed source scope.
- **Unresolved addresses/stops:** Search may show `?` matches in relaxed mode. Record denominators and do not imply exact geographic matches.
- **Mixed foreign prices:** Their IRR component is not a payable total. Display components and exclude from IRR sorting/filtering as a comparable base.
- **Private catalog copy:** It represents a dated snapshot, not live deployed state; do not describe screenshots as production verification.

## Migration Plan

No production migration in this order. A later approved rollout would review/merge the branch, recapture or re-normalize Arand in the target catalog, run the offline search rebuild if needed, enable v2 deliberately, deploy through the guarded script and smoke meta/search/detail/v1. Rollback disables Arand's Tours registration or the v2 flag; production operations remain outside this preview.

## Open Questions

The exact Arand origin and stop coverage and final preview counts will be measured and recorded in verification; no placeholder estimate is treated as a contract.

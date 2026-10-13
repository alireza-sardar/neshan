## Why

The registered Arand crawler has qualified, validated fixed-date offers, but Arand is still disabled in unified Tours. The owner wants a reviewable version of the Mini App that includes those offers while keeping the running service and shared catalog unchanged.

## What Changes

- Add an Arand-owned v2 search adapter and honest filter capability manifest for its validated offers.
- Correct Arand's mixed-currency component ownership so the advertised IRR and foreign-currency parts remain visible without creating a comparable final IRR price.
- Enable Arand only on an isolated preview branch, build its projection in a private catalog copy, and verify common search/detail/UI behavior with a disposable loopback preview session.
- Record geography, eligibility, filter congruence, API, UI and resource evidence, including unknown fields and incomplete foreign prices.
- Preserve the shared v2 API, v1 behavior, quote semantics and agency-neutral frontend contract. A separate `show-mixed-currency-tour-prices` change handles the generic price UI. No deployed service, shared catalog or production flag is changed.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `arand-tour-crawler`: Specify the Arand-specific mapping and review gate for unified Tours preview publication.

The existing `agency-framework`, `tour-normalization`, `tour-catalog`, `telegram-tour-browser` and `tour-query-pricing` contracts are preserved and verified rather than changed.

## Impact

Arand's agency adapter and search facts, private search projection and preview evidence/tests. The isolated branch can later be reviewed for an explicit production rollout; preview work itself does not deploy, restart or write the shared catalog.

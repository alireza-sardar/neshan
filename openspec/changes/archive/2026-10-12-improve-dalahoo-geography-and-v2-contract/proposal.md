## Why
Dalahoo's unresolved addresses and geography reduce useful exact matching. The frontend also needs explicit v2 response examples, zero-count/availability facets, rollout gating and per-offer live-quote inputs.

## What Changes
- Expand reviewed exact geography and address aliases using source-owned evidence, keeping ambiguous names unresolved with recorded reasons/provenance.
- Supply contextual zero-count facet options and availability facets.
- Expose safe per-offer quotation inputs and a documented opt-in backend rollout flag while preserving v1/quote semantics.
- Document places, multi-offer detail, warnings and automatic/manual projection lifecycle with real sanitized responses; measure before/after coverage and resources.

## Capabilities
### New Capabilities
None.
### Modified Capabilities
- `tour-normalization`: evidence-qualified exact geography resolution and ambiguity.
- `telegram-tour-browser`: complete v2 frontend metadata/facet/quote-input/rollout contracts.
- `tour-catalog`: explicit projection compatibility and refresh lifecycle.

## Impact
Shared geography/projection/service, Dalahoo adapters, backend rollout metadata, tests, evidence/inspection scripts and docs. No frontend/worktree edits, deploy, push, service restart or source availability changes. Observe representative geography through existing operator CDP before claiming source fidelity.

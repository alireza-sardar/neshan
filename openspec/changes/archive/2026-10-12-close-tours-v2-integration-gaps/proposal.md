## Why

Real Tours v2 integration exposed a null-parent crash, unexplained date kinds and duplicate Tahagasht choices. Shared promotional images and projection incompatibility also make search cards and rollout confusing.

## What Changes

- Make canonical place autocomplete tolerate unknown country and parent values.
- Keep every globally known filter option visible with contextual zero counts, including availability.
- Give every indexed offer an explicit fixed, window, on_request or unknown date kind, without assigning flexible timing without evidence.
- Merge genuinely duplicate Tahagasht presentations into one v2 detail choice while retaining all underlying offer IDs; keep distinct source variants separate.
- Expose safe offer quote controls and mark reviewed promotional or shared asset images as generic.
- Return a typed projection-rebuild response when a reader encounters an incompatible index. Document one-version rollout and the manual rebuild.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `tour-normalization`: explicit unknown date kind and promotional-image provenance.
- `telegram-tour-browser`: stable places, complete facets, distinguishable detail choices, quote inputs and typed compatibility error.
- `tour-catalog`: versioned projection rebuild compatibility.

## Impact

Backend projection/search routes, Telegram v2 handler, tests and unified search documentation. V1 and live quote request/response semantics remain unchanged. No frontend, crawler collection, deployed service or operator browser state is changed by this proposal.

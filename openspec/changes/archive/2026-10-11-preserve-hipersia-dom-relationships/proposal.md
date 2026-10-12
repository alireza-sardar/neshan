## Why

The revised agc-init requires evidenced DOM group ownership before flattening. Hipersia currently flattens authored sections together, derives every hotel's combination page-wide, and detects per-person basis anywhere in a table. It loses source parent/member identity and can borrow dates, hotel companions or headers across source groups.

## What Changes

- Preserve capture-scoped authored group, hotel member and price table/row identities, order, selectors, headers and uncertainty in raw facts before normalization.
- Build accommodation combinations only within evidenced authored groups; retain individual member facts and keep alternative/repeated groups separate.
- Scope price basis and value ownership to demonstrable table/header/row structure; retain incomplete/ambiguous rows as partial rather than borrowing neighboring values.
- Preserve explicit associations through normalized metadata, field evidence, catalog writes and exports; retain unknown rate/accommodation relationships where the source has no link.
- Version parser and normalizer for offline replay of existing sanitized captures; keep prior captures and lifecycle/resource bounds intact.
- Verify independent attached Chrome/CDP boundaries/cardinality and saved output, add relationship regressions and document actual limitations.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `hipersia-archive`: strengthen source-fidelity normalization with structural ownership and explicit uncertainty.

## Impact

Hipersia extraction/normalization, existing archive extraction caches, isolated diagnostic exports/tests and documentation. Shared ABC, domain schema/catalog API, HTTP budgets, current-offer rules, unknown inventory, unsupported quotes and other providers remain unchanged. No new dependencies, deployment, booking or customer archive rewrite. Required live source observation uses the existing known-profile Chrome/CDP and preserves operator tabs.

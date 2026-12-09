## Context

The remote backend returns individual offers for the two-date sample package.
The UI presents choices from the existing detail endpoint.

## Decisions

Verify both agencies through search, choose an offer through the detail route,
and keep the same sample data and boundary checks. The portfolio branch
contains the portfolio changes and uses the currently published backend.

## Risks / Trade-offs

The older branch exposes fewer catalog features and provider adapters. Keep its
README claims scoped to the code it contains.

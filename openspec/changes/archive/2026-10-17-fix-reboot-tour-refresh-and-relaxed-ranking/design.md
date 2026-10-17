## Context

The deployed refresh timer uses only monotonic six-hour triggers. Boot reset the clock and delayed an already overdue refresh, so all catalog offers aged out. The v2 explicit sorts order eligible relaxed rows directly by price/date/duration, allowing a cheap offer with unknown destination to lead a city search. The stored offer-search facts do not need to change.

## Decisions

1. Add repository-owned user service and timer templates. The timer combines `OnBootSec=5min` with a six-hour wall-clock schedule, `Persistent=true`, and up to two minutes of jitter. The service continues to call the existing bounded refresh script, whose nonblocking `flock` is the single-instance guard. The controller alone installs/reloads user units. The Telegram deploy script does not install these units, so it is unchanged.
2. Treat a chosen destination as an exact evidenced filter in `_select` for both modes. A missing destination is excluded. Other unknown fields retain relaxed semantics. This removes misleading unrelated results while preserving flexible secondary matching.
3. For explicit price, departure and duration sorts, order by count of unknown active predicates ascending, then by the existing sort keys. Fully matched results form the first tier; relaxed results retain badges. Best already orders matched predicate count first. Facet queries use the same `_select` eligibility, so totals and counts stay aligned.
4. Bump `RANKING_VERSION` to invalidate existing cursors. Do not bump the stored projection version for this change because no indexed facts or schema change. Main already contains an `offer-search-7` writer while the running service reads `offer-search-6`; deployment must stage a catalog rebuild with the current writer before restarting the reader. No shared catalog write occurs in this change.

## Verification and rollout

Use fixture searches covering destination unknown exclusion, explicit sorts with unknown secondary facts, totals/facets, cursor version, and unchanged strict behavior. Verify unit syntax with `systemd-analyze verify` and calendar calculation. Run focused and baseline unit tests, strict change validation, archive, then strict canonical validation. The controller copies units to the user systemd directory, reloads the manager, enables/restarts only the timer, stages an `offer-search-7` catalog rebuild and uses the guarded Telegram deployment path. Roll back by restoring prior code/catalog and timer unit, then reloading systemd. No crawl, production unit write, or service restart is performed here.

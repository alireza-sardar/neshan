## Context

At 15:16 UTC on 2026-10-27 the deployed refresh invoked Eligasht with
`--max-requests 2400 --seconds 2400`, while the transport still rejected values
above 1,800. The crawler made no request and the independent projection marked
only Eligasht unavailable. A successful Dalahoo result also retained a prior
`partial_refresh_failed` warning, so refresh status may be read from historical
runs rather than the latest relevant outcome.

## Goals / Non-Goals

- Make the production refresh argv and Eligasht transport limits compatible and
  test their construction together without a network call.
- Preserve independent agency refreshes and expose a failure only until its
  newest relevant run succeeds.
- Measure a private, scheduled-equivalent Eligasht run and locate the reported
  refresh-service memory peak.
- Do not restart services, write production catalog data, alter credentials, or
  add a process memory limit in this hotfix.

## Decisions

### One compatible bounded Eligasht envelope

The scheduler and transport accept the same upper bounds: 2,400 requests and
2,400 seconds. A completed private shard required 1,187 requests and 1,575
seconds including enrichment, so this retains the demonstrated coverage margin
inside the six-hour cadence. A test constructs the scheduler's actual argv,
parses it through the Eligasht CLI and builds the crawler/transport with no
network. Equivalent command-shape assertions cover the other scheduled
agencies. Duplicating independently chosen numeric limits is rejected because
it allowed the production drift.

### Latest relevant refresh status

Projection state derives from the latest completed refresh for each agency.
A later successful run clears only that agency's prior partial-failure state;
a new failure remains visible and never removes other agencies' queryable rows.
This uses existing run/outcome evidence rather than treating a historical error
as permanent.

### Measurement and memory containment

The rehearsal uses a SQLite backup and `--copy-only` private archive/catalog
arguments, never the production paths. It records child crawler RSS separately
from parent/catalog-projection work where available. The deployed 1.6 GB
service HWM is diagnosed before imposing `MemoryMax`: a premature cap could
kill a catalog rebuild and leave an incomplete projection. If the aggregate
catalog/projection phase is the driver, the existing batch-persistence proposal
is the follow-up; if a child is the driver, its agency-specific bound is
proposed with a measured safe threshold.

## Risks / Trade-offs

- [A 2,400 cap permits a longer stuck child] → elapsed cap, single instance
  lock, one pooled connection and retry budgets remain enforced.
- [Successful latest run masks an earlier partial problem] → latest evidence is
  correct for current availability; run history and metrics remain retained.
- [Copy rehearsal differs from service-level memory] → report that limitation
  and collect phase/process values instead of claiming a production equivalent.

## Migration Plan

Controller fast-forwards the reviewed commit, then either waits for the 18:00
UTC timer or intentionally starts one guarded refresh. No projection-version
change or catalog rebuild is required by this code-only compatibility/status
fix. Roll back by returning to the preceding application revision; existing
catalog rows and refresh history are untouched.

## Open Questions

- Whether measured phase RSS warrants a future systemd `MemoryMax` remains a
  controller/owner decision after this hotfix measurement.

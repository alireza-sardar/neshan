# Verification — 2026-10-11

## Scope and delivered guidance

Reviewed the maintained agc/agc-init skills, skill-creator instructions, the agency framework/audit/workflow contracts and the Tahagasht HTTP/live-quote resource report and archived design. Updated only agc-init's instructions, preserving frontmatter, UI metadata, parent routing and canonical behavior. No runtime, dependencies, source API, deployed service, archives or customer data changed.

Added concrete guidance for pooled client ownership/lazy creation/cleanup; streamed payload/parse bounds; source scope, timeout and retry semantics; bounded frontier/worker admission; source-observed pagination; offline parsing/versioned selective reprocessing; incremental/staged checkpoint updates and failed versus empty results. Conditional live-quote guidance covers explicit inputs, bounded choices/jobs, duplicate coalescing and cancellation, cache identity/observation time/idle expiry, transient opaque context and separate persistence bounds. Acceptance now compares semantic source facts and records response bytes, CPU and correctly scoped memory measurements.

Tahagasht endpoints and numeric limits remain a linked implementation example, not universal agency defaults. Existing source observation/ABC/current-offer/exact-location policy remains owned by the parent and root instructions. Delta is the entire unchanged Efficient agency collection planning and verification requirement with all four scenarios, for installed-version preservation.

## Checks

- skill-creator quick_validate: passed using `.venv/bin/python` with command-local `PYTHONPATH=/usr/lib/python3/dist-packages` to access existing system PyYAML. Initial normal invocation could not import yaml in the project venv; no package was installed and no environment/configuration persisted.
- Local Markdown reference resolution: both references exist (parent skill and measured refactor document).
- `git diff --check`: passed.
- Manual decision review:
  - Public HTML with all cards preloaded: verify through CDP, use bounded pooled HTTP, no invented page requests, then offline source parsing and resumable incremental persistence.
  - Session-dependent source requiring rendering: parent-required observed rationale and smallest attached-browser fallback retained; offline parsing applies only where verified source facts suffice.
  - Agency without a supported quote flow: keep unsupported capability explicit; conditional cache/quote instructions do not introduce an all-date sweep or new API assumption.
  - Interrupted refresh or schema drift: completed units remain retained and unfinished units resumable; unexpected content does not become an empty successful listing.
  - Live duplicate/cancellation/expiry: bounded coalescing preserves other waiters, observation time and idle cleanup; transient contexts never reach stored/public results.
  - Memory review: report workload, process/service/browser scope and actual measurement method; response size does not imply the same peak RAM, inherited unrelated high-water marks are not accepted as crawler measurements.

## Limitations

Documentation-only revision: no new live source probes, benchmark, runtime tests or service restarts were needed/performed. Structural validation and manual decision review do not establish future provider behavior or performance. Prior scoped Tahagasht evidence motivates these instructions; each new agency still requires its own source observation and runtime verification. No independent subagent forward-test was needed for this focused edit.

## OpenSpec

Strict change validation and normal archive/canonical validation results are recorded after execution below.

- Strict change validation passed. Normal archive reapplied one unchanged requirement. Canonical strict validation: 26 passed, zero failed.

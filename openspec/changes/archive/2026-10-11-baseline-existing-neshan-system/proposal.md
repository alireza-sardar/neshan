## Why

Neshan already contains map search, enrichment, ranking, authenticated Telegram search, and a multi-agency tour archive/catalog, but its behavior is recorded across code, tests, usage documents and conversations. Establish one reviewable OpenSpec baseline and a durable rule requiring workflow artifacts for every subsequent system change, as requested by the project owner.

This is a retrospective specification migration dated 2026-10-11. Existing capabilities are being added to OpenSpec for the first time; they are not features implemented by this change. The adoption policy is new. No fictional historical change dates or implementation checklists will be created.

## What Changes

- Specify the existing workflows end to end, with observable requirements, successful and failure scenarios, source/test references and explicit coverage limitations.
- Populate project context and artifact rules in `openspec/config.yaml`.
- Add a permanent root `AGENTS.md` rule and a practical workflow guide covering feature work, corrections, refactors, configuration, schema/data changes and documentation maintenance.
- Record the upstream manuals revision, installed CLI version and baseline verification evidence.
- Validate, synchronize the initial delta specs into canonical specs, and archive this completed adoption change.

## Capabilities

### New Capabilities

The following are new specification files for existing capabilities, except `openspec-workflow`, which establishes the new development policy:

- `browser-session`: Local Chrome attachment, resource ownership and public-data privacy.
- `geographic-scoping`: Iran provinces, global countries/regions, world planning and polygon filtering.
- `neshan-discovery`: UI-derived query/category discovery and bounded geographic coverage.
- `neshan-enrichment`: Public details, related resources and bounded collection.
- `crawl-checkpoints`: Durable state, identity, deduplication, migration and resume.
- `crawl-pacing`: Shared browser lane, provider pacing, retries and cooldowns.
- `neshan-api`: CLI/library/local HTTP controls, validation and partial errors.
- `google-discovery`: Google UI search, response correlation, fallbacks and action accounting.
- `google-enrichment`: Identity-checked details, About/Menu, photos and reviews.
- `google-ranking`: Explained relevance, reputation, visibility, nearby and offline ranking.
- `google-api`: Google CLI/local HTTP and catalog/health interfaces.
- `crawler-audits`: Sanitized protocol, integrity and bounded acceptance evidence.
- `agency-framework`: Registered agency isolation, provider contracts and resumable imports.
- `tahagasht-archive`: Public scoped inventory, tour expansion, magazine and versioned evidence.
- `tahagasht-search-observations`: Explicit dated flight/hotel searches and separate observations.
- `tour-normalization`: Validated tour entities, exact source locations, dates and ordered routes.
- `tour-current-availability`: Positive main-list evidence, native filtering, expiry and freshness.
- `tour-catalog`: Immutable catalog history, associations, evidence and agent interfaces.
- `tour-query-pricing`: Same-offer filters and conservative exact-party price calculations.
- `telegram-auth`: Telegram signed identity, sessions, ownership and mutation protection.
- `telegram-search-jobs`: Allowed cities, atomic lifetime quota, queue, timeout, stop and restart behavior.
- `telegram-results`: Streaming, private views, rankings, saved searches and Persian UI.
- `telegram-tour-browser`: Authenticated current-only tour browsing, filters, route presentation and details.
- `deployment-operations`: Local services, temporary tunnel, bot integration and scheduled refresh.
- `openspec-workflow`: Mandatory proposal/spec/design/task maintenance, verification and archive policy.

### Modified Capabilities

None: canonical OpenSpec specs are initially empty. Future changes must use deltas against this baseline.

## Impact

Files affected: OpenSpec artifacts, root `AGENTS.md`, workflow documentation and a README entry point. Existing Python modules, user databases, Chrome, deployed services, bot credentials and crawl quotas are not migration targets. No runtime dependency or API contract changes are required.

Verification: installed CLI artifact/status instructions, strict change and canonical-spec validation, existing isolated unittest suite, source/test path checks and archive parity checks. Live audits are documented as prior evidence and optional future runbooks; this documentation migration does not authorize spending user search quota or interrupting running jobs.

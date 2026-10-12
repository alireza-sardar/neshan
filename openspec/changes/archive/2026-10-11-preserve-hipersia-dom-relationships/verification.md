# Verification — 2026-10-11

## Delivered

Hipersia parser `hipersia-html-v3` records capture-scoped native card groups,
authored blocks, accommodation members and table/header/row/cell ownership before
flattening. It retains parent references, published IDs, order, raw fields and
uncertainty. Normalizer `hipersia-public-v3` preserves complete combinations,
individual city/stars/nights/explicit meals, repeated labels in distinct groups,
evidenced panel associations, group-owned conditions and unknown alternatives.
Rates without explicit accommodation scope remain unbound. Multiple programs
are not concatenated into invented travel chronology. Bad/missing cells and
generic members retain raw evidence/partial flags without borrowing values.

Price basis comes from scoped amount-column headers (bounded logical span grid),
not unrelated table text. Field evidence uses member/cell selectors, and normalized
source IDs/raw payloads include parser version for distinct derived history.
Existing selective offline extraction, immutable captures, shared ABC/base events,
HTTP lifecycle/budgets, current-offer fidelity and unsupported quotes remain intact.
No dependency, shared domain schema, production archive, deployment or service
restart was changed. Existing unrelated Tahagasht/UI worktree changes were preserved.

## Fresh source observation and comparison

Real Playwright attached to the existing known-profile operator Chrome at
`http://127.0.0.1:9339` under BrowserLane, reusing one owned page. Public homepage
tour-preview XHR, native filter/list documents and detail document GETs were
observed. The page/listener was closed and original operator tabs remained open.
Public sanitized structural captures are private under ignored
`var/hipersia-relationships/cdp/`, not published session/network identity.

- Both native lists had six cards each and no observed pagination. Independent DOM card order/titles matched the saved anonymous source groups.
- Eight details (90907, 109102, 92431, 111689, 119012, 92388, 90944, 90945) each had one authored section. Table/header/row cardinalities, displayed cells, spans and per-person price basis matched the independent rendered DOM. Brazil had two separate rate rows; China no table; the other samples one row each. Whitespace was removed for semantic comparison, not source field association.
- China had one accommodation list with exactly two named members, ordered MERCURE WANSHANG / SAN WANT, respectively Beijing / Shanghai, four stars each and four nights each. No member meals were supplied by those clauses, so both stayed unknown despite a separate breakfast service. Generic Iran's hotel-night statement remained an unknown member, not a fabricated named hotel.
- Current price tables were separate tour-level blocks without an explicit hotel-group reference. They remain unbound. No shared hotel-combination rate, tab/panel association or nontrivial span was claimed as a live Hipersia offering; synthetic fixtures exercise those rule requirements using the observed source vocabulary.
- Fresh `PYTHONPATH=. .venv/bin/python scripts/audit_hipersia.py --errors-only --output var/hipersia-relationships/states` inspected a nonexistent numeric service: HTTP 200, no serviceContent, parser rejected. Native inventories were nonempty; controlled native DOM mutations verified explicit zero acceptance and malformed-card rejection. Those empty/drift states are explicitly synthetic. Original tabs preserved.
- The reusable audit helper now retains independent authored member counts and price table/header/cell spans alongside previous public semantic facts. It records no credentials, authorization headers, cookies or booking contexts.

## Persisted/exported association acceptance

Ten meaningful relationship tests use isolated Store and TourCatalog paths,
normalize through the shared provider, reread saved bundles, run catalog verification
and compare complete JSONL export with persisted models. Cases cover:

- Two complete alternative combinations sharing one hotel name but different companions/stars/nights/meals/rates; each rate and explicit date remains bound to its own complete option.
- Source member order versus unknown chronological order across two programs; conflicting durations remain unknown, explicit alternative origins remain separate.
- Missing/generic members, missing/duplicate panel references, unrelated header/body labels, shared headers and rowspan labels, multilevel colspan headers, malformed/missing/spanning price cells and unresolved header references. Raw values and unknowns survive; neighboring dates/prices/meals are not borrowed.
- Capture ordinals are not permanent hotel identities across refreshes; product identity remains stable. Field selectors/provenance, parent refs, parser/capture scope and normalized source version survive persistence/export.

The fixture `relationships-synthetic.html` and variants are documented as
synthetic, not Hipersia inventory. Current live named accommodation had no rates;
therefore no source rate/hotel association was invented for it. Hipersia's current
offers remain unknown and are not newly shown in the Mini App; the affected
presentation check is the existing normalized catalog/export path. No app change
or authenticated app deployment check is implied.

An isolated copy of the earlier diagnostic legacy archive preserved all **30
original snapshot rows** byte-for-byte, including hashes/times/facts. Final offline
replay imported 12 tours and repeat import skipped all 12, with HTTP client creation
patched to fail if attempted. Shared archive/catalog verification passed SQLite
integrity, foreign keys, source/version hashes, valid references, projections and
search indexes. Full normalized JSONL retains v3 source group ownership and parser
version. Original legacy archive and earlier exports were untouched.

## Resource and lifecycle acceptance

Live collection used an isolated archive with unchanged two fixed workers,
0.8-second pacing, 30-second request timeout, default 100 attempts/300-second
overall deadline, three GET attempts maximum, 2 MiB streamed decoded body bound,
25,000 nodes/100 depth/2 MiB characters, two native filters, at most 20 pages and
20 pending page URLs per list and 2,000 selected identities. New table grids are
bounded at 20 columns/span and 1,000 rows; omitted/ambiguous layout is recorded
partial with the complete sanitized source snapshot retained.

| Workload | Attempts | Decoded bytes | Saved / failed | HTTP concurrency | Wall seconds | CPU seconds | VmHWM KiB |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| Two-attempt cutoff | 2 | 76,254 | 0 / 0 | 1 | 2.490 | 0.058 | 60,108 |
| Same-archive resume | 14 | 1,175,969 | 12 / 0 | 2 | 21.130 | 0.357 | 65,896 |
| Fully cached resume | 0 | 0 | 0 / 0; 12 skipped | 0 | 0.010 | 0.002 | 65,896 |
| Final offline replay/import/verify/export | 0 | 0 | 12 imported; 12 repeat skipped | 0 | 2.797 | 1.300 | 67,956 |

Cutoff stayed partial/pending; resume reused the completed first list. Each active
live run created/closed one pool; cached resume created zero clients. After closure
and two idle seconds the live process retained 65,896 KiB (about 64.4 MiB), with
0.000170 CPU seconds over the idle interval. RSS includes Python/runtime/SQLite
retention, not just response bodies. Offline replay was measured in a separate
process (peak about 66.4 MiB); checks/copy/enumeration outside its timing are not
included. Live metrics preceded final source-version/metadata refinements, which
were covered by final focused and offline acceptance; no new transport work was
introduced by those refinements.

Memory uses Linux `/proc/self/status` VmHWM/VmRSS, not an inherited `ru_maxrss`.
These process measurements exclude operator Chrome and deployed service. A payload
cap is not a process memory cap; these scoped workloads are not universal bounds,
zero-idle-resource promises, exhaustive website inventory or booking availability.

## Automated verification and completion

- `.venv/bin/python -m unittest tests.test_hipersia_relationships tests.test_hipersia tests.test_hipersia_lifecycle tests.test_travel_crawlers tests.test_travel_catalog -q`: **67 passed** on final runtime code, including existing cutoff/resume, drift, cancellation/owned-task cleanup, zero-client idle, scope/robots/retries, ABC/help/checkpoints, money/calendars and source routes.
- `.venv/bin/python -m unittest discover -s tests -v`: **266 run, 265 passed, one skipped**, 31.874 seconds. The skipped test is the unrelated opt-in Tahagasht CDP check. The broad run also saw concurrent unrelated workspace changes; they were not modified here. Final header-uncertainty/source-version/provenance refinements were followed by the 67 focused checks and isolated final offline verification.
- `git diff --check`: passed. Strict change validation passed before implementation and after completed tests/artifacts.
- All required Hipersia attached-session, relationship, saved/exported output, error, lifecycle and resource checks completed. Missing historical span/IDREF attributes cannot be recovered by guessing. Current sources without explicit rate/accommodation links remain unknown.

`openspec archive preserve-hipersia-dom-relationships --yes` completed with every
task checked and synchronized the full modified requirement through normal
validation. Artifacts/evidence are preserved at
`openspec/changes/archive/2026-10-11-preserve-hipersia-dom-relationships/`.
`openspec validate --specs --strict --no-interactive`: **26 passed, zero failed**.
The capability index records four Hipersia requirements/19 scenarios. Final
whitespace validation passed.

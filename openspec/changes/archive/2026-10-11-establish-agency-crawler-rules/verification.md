# Permanent agency crawler policy verification

Date: 2026-10-11.

## Delivered scope

Permanent owner rules now require the shared agency ABC/registry contract, direct known-profile Playwright/CDP website observation for agency implementation/debugging, and efficient verified request-based collection with critical CPU/memory management. Root `AGENTS.md`, OpenSpec project context/artifact rules, the workflow guide and README onboarding carry the rules outside generated integrations. The three affected canonical capabilities are synchronized through normal archive. Existing source-specific and Google/Neshan browser contracts remain intact.

## Actual checks

- `.venv/bin/python -m unittest tests.test_travel_crawlers tests.test_travel_catalog.DomainTests.test_contract_requires_all_abstract_methods tests.test_travel_catalog.CatalogTests -v`: PASS, 13 tests. Covers agency dispatch/help, archive separation, loopback CDP validation, required abstract methods, validated catalog associations, independent provider resume/retry, retained unknown/raw fields and source integrity.
- `.venv/bin/python` registry probe: PASS. The registered Tahagasht provider inherits `BaseTravelCrawler` and has matching identity; a temporary non-ABC factory is rejected. No browser or archive connection was made.
- Policy/document review: PASS. All four durable policy surfaces include the ABC, its five required components, Playwright/CDP observation, HTTP/API preference and CPU/memory rules. Local Markdown document targets exist; root instructions are outside generated markers.
- `openspec instructions design --change establish-agency-crawler-rules --json`: PASS. The installed CLI loads the permanent agency context and the transport/resource design rule.
- Modified-delta preservation check: PASS. All prior scenarios of Provider contract validation and Durable policy ownership are retained verbatim.
- `git diff --check -- AGENTS.md README.md docs/OPENSPEC_WORKFLOW.md openspec/config.yaml`: PASS.
- `openspec validate establish-agency-crawler-rules --type change --strict --no-interactive`: PASS.
- `openspec archive establish-agency-crawler-rules --yes`: PASS. Normal validated archive synchronized two modified and two added requirements across the three existing capabilities and retained the complete change artifacts.
- `openspec validate --specs --strict --no-interactive`: PASS, 25 specifications passed and zero failed.
- Post-archive preservation review: PASS. All 15 pre-existing requirements and 24 pre-existing scenarios in the three affected capabilities remain; unchanged requirements retain their full bodies.
- Affected capability-index counts: PASS (`agency-framework` 5/10, `crawler-audits` 5/8, `openspec-workflow` 7/17 requirements/scenarios). The historical adoption totals remain labelled as historical.
- Final scoped `git diff --check` for the eight updated existing documents/specs: PASS. The policy change is committed separately from the concurrent Tahagasht runtime/audit work.

## Limitations and preserved work

This change delivers agent/process rules and documentation. No crawler runtime code, transport, dependency, database or deployment was changed; no new hook or automated performance gate was installed. Live website observation and CPU/memory benchmarks were not run for this documentation change. Existing crawler resource performance is not certified by these checks. Future agency runtime work must perform the required scoped observation and record actual resource evidence/limitations.

Concurrent Tahagasht audit/source edits were left in place and remain outside this policy change. The operator Chrome, known profile, pre-existing tabs, shared CDP lane and services were untouched. Generated skills were not regenerated or edited.

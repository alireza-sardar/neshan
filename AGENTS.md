# Project instructions

## Mandatory OpenSpec workflow

The project owner requires OpenSpec for **every new feature and every system change**. Before editing implementation, create a named change under `openspec/changes/` or update the relevant active change. This includes bug fixes, refactors, configuration/dependency changes, schema/data migrations, UI changes and documentation. Read-only investigation does not require a change.

1. Read [the workflow guide](docs/OPENSPEC_WORKFLOW.md), [the capability index](openspec/README.md), relevant canonical specs and any related active change.
2. Create or update `proposal.md`, needed `specs/<capability>/spec.md` deltas, `design.md` and numbered `tasks.md` before dependent implementation. Keep small changes concise. Follow the installed CLI's `status` and `instructions` dependency order.
3. Reuse capability names. For `MODIFIED`, include the **entire requirement and all retained scenarios**. For unchanged behavior, record preserved contracts and verification; do not invent behavior. Follow the guide's installed-version preservation procedure.
4. Update artifacts when intent, requirements or design changes, before dependent work continues. Implement tasks and check them only after completion.
5. Run meaningful verification and strict OpenSpec validation. Record actual results and limitations. Unresolved implementation or required checks stay active.
6. Synchronize completed deltas through normal validated archive, then validate canonical specs. Preserve archived proposal/design/tasks/evidence. Do not bypass validation or silently skip synchronization for behavioral work.

This is permanent repository policy. Keep it outside generated integrations and legacy managed marker blocks so `openspec init`/`update` cannot overwrite it. The config reinforces this rule. Do not upgrade the CLI or regenerate integrations merely to perform a feature change.

## Project constraints

- The app combines Neshan/Google Maps collection, agency crawlers, a normalized tour catalog and a private Telegram Mini App. [README.md](README.md) and [docs](docs/) describe interfaces.
- Preserve the running operator Chrome and shared CDP lane. Use the existing loopback session; never restart it or close operator-owned tabs as routine cleanup. Do not restart deployed services for documentation work.
- Keep provider checkpoints, agency raw archives and normalized catalogs separate. Preserve resumability, partial-status reporting and evidence provenance.
- Only show fresh, positively evidenced current tour offers in the app. Empty native upcoming-filter results cannot erase independent qualifying availability evidence. Published offers do not guarantee inventory.
- Departure/destination filters must match exact source locations/aliases. Preserve every evidenced itinerary stop in order with arrows. Do not infer stops from connecting flights or collapse alternative origins into one trip.
- Never read or publish deployment credentials to fill documentation. Cookies, authorization headers, Telegram secrets and user/job data stay private. Use placeholder environment variable names in examples.
- Use `.venv/bin/python` for project verification. Select relevant tests first; the isolated baseline command is `.venv/bin/python -m unittest discover -s tests -v`. Live browser checks need a suitable idle session and an explicit account of their scope.

## Reporting

Summarize the delivered change, verification results, remaining limitations and OpenSpec change/archive path. Do not present a bounded crawl as exhaustive or a skipped check as passed.

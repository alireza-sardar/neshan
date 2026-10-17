## Why

Narvan's current classifier treats a source-declared Telegram registration channel as a generic contact link, rejects every international tour by family, and requires hash-locked route reviews. A bounded audit found 30 listed future unsold candidates but no current offers. The `normalize` command also fetched the website despite promising offline reprocessing.

## What Changes

- Qualify a Narvan tour from fresh per-tour listing, schedule, positive product or equivalent registration evidence, and negative overrides; distinguish registration requiring capacity confirmation from confirmed inventory. Remove blanket international rejection.
- Extract explicit origins and ordered visits from authored narrative with provenance; retain ambiguous or missing facts as unknown. Retain manual annotations as narrow overrides without making a whole-program hash a general eligibility gate.
- Keep prices and traveler basis honest, using WooCommerce seat evidence where present and an explicitly unspecified basis otherwise.
- Make archive-only normalization perform zero network requests and report missing captures as unresolved rather than fetching them.
- Add an agency-neutral registration label in the unified Tours presentation, revise project and crawler-skill guidance, and report a dated rejection funnel.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `narvan-tour-crawler`: per-tour registration evidence, narrative origin/route, price basis, and offline normalization.
- `agency-framework`: general onboarding interpretation of agency-declared registration channels and narrative/commerce facts.
- `crawler-audits`: require rejection-reason funnels and verify offline command isolation.
- `tour-current-availability`: distinguish evidenced registration from a generic contact link without claiming inventory.
- `telegram-tour-browser`: show the agency-neutral confirmation label when an offer uses a registration channel.

## Impact

Narvan extraction, normalization, provider/CLI, source fixtures and tests; shared v2 offer presentation if needed to carry a generic registration label; `AGENTS.md`, `$agc`, `$agc-init`, `$agc-front` and Narvan documentation. All acceptance writes target a private dev catalog. Narvan remains disabled for Tours, and no shared catalog, deployed service or operator Chrome state is changed.

# Verification — Arand lessons in agency skills

## Delivered guidance

- `$agc-init` now asks for a source-owned option/rate/stay matrix, separate exact and estimated price components, unavailable traveler categories without invented zero amounts, and a decision between bounded recapture and offline re-normalization based on retained evidence.
- `$agc-front` now traces distinct choices from bundle through projection, search, detail and generic UI; checks price completeness and owned hotels; and describes fresh staged production activation, matching registry enablement in normalization/rebuild/refresh, rollback and valid health checks. Preview-only instructions remain binding; prior owner authorization can authorize deployment without a redundant approval request.
- No runtime code, UI, catalog, service configuration or canonical behavior changed. The two unchanged canonical requirements were compared byte-for-byte at the requirement-block level with their preservation deltas.

## Read-only dry run against dated Arand evidence

| Skill check | Archived observation | Result for guidance |
| --- | --- | --- |
| Each rate option owns its hotels and traveler categories | The seven-page 2026-10-13 `openspec/changes/archive/2026-10-13-preserve-arand-hotel-rate-options/verification.md` found ten groups; Kenya 9203 had a primary and ECO option with different three-hotel sets and four rates each | New matrix and UI trace would require both offers and prevent cross-option hotels/prices. The 5-star group title cannot become each hotel's star rating. |
| Partial and extra costs stay separate | 9203 source stated USD base, approximate 205,000,000 toman airfare and passenger-paid USD 45 visa; Oman 9107's child category was unavailable | Guidance keeps currencies and estimate status, emits no complete comparable IRR total and no zero child price. |
| Repair the missing layer | Seven URLs needed bounded recapture because captured group facts were absent; a later prose-visa normalizer repair reused archived evidence with zero HTTP requests | New decision path selects recapture only for missing raw facts and offline work when raw sections already contain the claim. |
| Preview and production are separate evidence | Private preview had 37 products / 40 offers; later fresh production qualification had 32 products / 35 choices in `openspec/changes/archive/2026-10-13-deploy-arand-unified-tours/verification.md` | Guidance does not pin a preview count, and requires matching reader/projection, registry enablement and unaffected-agency checks before production. |

The archived Arand source observation used the operator CDP and saved scoped evidence. This documentation-only update did not repeat CDP navigation, source requests, catalog reads/writes or deployment. The archived counts are dated examples, not current inventory assertions. No new resource workload was run; the focused local test process completed in 0.956 seconds wall time as measured by the command runner, and its resource use was not measured separately.

## Checks

- `python3 /home/sapo/.codex/skills/.system/skill-creator/scripts/quick_validate.py .codex/skills/agc-init` and the same command for `agc-front`: both `Skill is valid!`. The first attempt with `.venv/bin/python` failed because the project virtualenv lacks PyYAML; system `python3` has PyYAML 6.0.3 and ran the unchanged validator successfully.
- `.venv/bin/python` local Markdown-link check over both skills: **45 checked, 0 missing**.
- `.venv/bin/python` canonical/delta block comparison: `agency-framework` and `deployment-operations` preservation deltas identical to their canonical requirements.
- `.venv/bin/python -m unittest tests.test_arand_provider tests.test_arand_tours_preview -v`: **22 tests passed**; no production data was accessed.
- `node tests/unified_tours_ui.test.cjs`: **passed**.
- `git diff --check`: **passed**.
- `openspec validate refine-agc-skills-from-arand --type change --strict --no-interactive`: **valid** before archive; normal `openspec archive refine-agc-skills-from-arand --yes` completed with all tasks checked.
- `openspec validate --specs --strict --no-interactive`: **28 passed, 0 failed** after archive; the two canonical spec files have no Git diff.

The baseline runtime suite was not repeated because no runtime behavior changed. The dated archived UI screenshots and source checks are evidence of the Arand implementation, not a new live verification for this skill edit.

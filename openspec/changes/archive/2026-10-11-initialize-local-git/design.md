## Context

No `.git` exists and no Git author identity is configured. Existing ignore rules protect `.env` files, `var/`, environments and build outputs, but omit Ruff's cache and five generated root search exports. The active Tahagasht audit is unfinished and must remain active.

## Goals / Non-Goals

Goals: a single local baseline commit on `main`, a clean working tree, retained project/OpenSpec files and private operational data exclusions.

Non-goals: runtime changes, completing unrelated audit work, deleting files, restarting services or Chrome, configuring remotes or publishing.

## Decisions

- Preserve all existing nonignored project content, including the bundled geographic datasets, fonts, generated customer deliverables, installed OpenSpec skills and active/archive artifacts. Existing archives describe earlier work; the initial commit does not pretend to reconstruct past commits.
- Add `.ruff_cache/` and anchored exclusions for `/locations.json`, `/google-locations*.json` and `/shoes.json`. These files are generated search results, not fixtures or application datasets. Keep all existing ignore rules. Do not force-add ignored files or read external deployment environment files.
- Use `git init -b main`; set author name/email only in repository-local configuration from the owner's supplied identity. No global settings or remotes change.
- Review candidate paths and scan candidate content for common credential patterns without printing matching values. Verify runtime exclusions with `git check-ignore`, inspect the staged inventory, and check Git integrity and a clean final tree. This bounded pattern scan cannot guarantee detection of every possible secret.
- Use an exact unchanged Durable policy ownership preservation delta for OpenSpec maintenance compatibility. Run strict change validation and normal archive followed by strict canonical validation. Preserve the other active change.
- Create the baseline commit, then finish evidence/task records and archive this change; amend the fresh baseline to include the verified archived records. If existing project files are concurrently edited, include their latest reviewed contents in the baseline without overwriting the writer. This avoids a circular requirement to record the commit before making it. Record the final hash in the user report rather than inside the commit itself.

## Risks / Trade-offs

Accidental inclusion of operational exports → anchored exclusions and staged-content review. Private data remains available locally but Git is not a backup of ignored runtime state.

Pattern scans may miss unknown credentials → review file types/paths and retain existing protected runtime boundaries; never claim exhaustive secret detection.

Application correctness is outside this maintenance change → verify Git/OpenSpec boundaries; no full application suite or live browser checks are needed because runtime source behavior is unchanged.

## Migration / Rollback

No deployment or migration. Git initialization and ignore-rule changes affect version control only. Any later removal of local Git metadata should be an explicit owner action; never delete project or runtime data as cleanup.

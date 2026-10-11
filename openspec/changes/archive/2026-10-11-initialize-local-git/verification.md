# Local Git baseline verification

Date: 2026-10-11.

## Delivered scope

Initialized local Git on `main`, configured only the repository-local owner-supplied author identity and created one baseline commit. The initial reviewed inventory contains 253 project files (approximately 12.6 MB uncompressed): source, tests, bundled geography, web assets, deliverables, documentation, installed skills and OpenSpec canonical/active/archive files. The evidence file itself is added during finalization.

Extended `.gitignore` for Ruff cache and five existing root search exports (`locations.json`, three `google-locations*.json` files and `shoes.json`). Existing environments, credential files, provider checkpoints, agency archives, normalized catalogs, private jobs and build/cache outputs remain excluded and retained on disk. No remote was configured; nothing was published.

## Actual checks

- `.venv/bin/python` candidate/staged inventory checks: PASS. Required project assets and the unfinished audit's planning files are included. Protected runtime/environment/cache paths and generated root search exports are absent from the staged inventory.
- Staged-content pattern scan across 253 files, including DOCX XML, extracted PDF text and decompressed bundled geography: reviewed three dummy credential URLs in rejection tests; no other findings for the checked Telegram, GitHub, AWS, OpenAI, private-key and credential-URL patterns. Values were not printed. This is a bounded pattern scan, not a guarantee of exhaustive secret detection.
- `git check-ignore -v`: PASS for `.env`, `.env.local`, `var/`, `.venv/`, build/dist/egg-info outputs, Python/pytest/Ruff caches and all five root search exports.
- Git assertions: PASS for `main`, one commit, the supplied author, no remotes, expected committed project files and a clean tree after incorporating a concurrent edit to `scripts/audit_tahagasht_dated_flow.py`. The existing writer's changes were preserved; the unrelated audit was not marked complete.
- `git fsck --full --no-reflogs`: PASS. Superseded commit objects from local amend operations can appear as dangling and do not indicate corruption.
- `openspec validate initialize-local-git --type change --strict --no-interactive`: PASS.
- The Durable policy ownership delta is unchanged from the complete canonical requirement/scenario; no runtime contract was altered.
- `openspec archive initialize-local-git --yes`: PASS; normal archive validated the completed change, synchronized the preservation delta and retained artifacts under `openspec/changes/archive/2026-10-11-initialize-local-git/`.
- `openspec validate --specs --strict --no-interactive`: PASS, 25 specifications passed, zero failed.

## Limitations

No application source behavior was changed by this setup. The application test suite and live browser/deployment checks were not run because this is version-control maintenance. This commit captures unfinished audit work as present, without asserting it is verified or complete. Ignored runtime data is not backed up by Git. Concurrent future writes can make the working tree dirty again after the reported snapshot.

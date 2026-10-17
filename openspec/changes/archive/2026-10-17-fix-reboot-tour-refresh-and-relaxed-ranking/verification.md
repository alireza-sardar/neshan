# Verification

Date: 2026-10-17. No production catalog write, source crawl, browser use,
service restart, or user-unit installation was performed. The controller's live
Istanbul sample is the reproduction scope; this change verifies the correction
with isolated catalog fixtures, not a post-deploy live query.

## Search

- `.venv/bin/python -m unittest tests.test_unified_tours_v2 tests.test_tour_refresh_timer -q`: 29 tests passed in 0.870 s.
- `.venv/bin/python -m unittest discover -s tests -v`: 513 tests ran in 38.303 s, OK with one skip. The command exited 0; detailed output was redirected to a temporary local log.
- Fixture cases cover an unknown selected destination excluded for best, price,
  departure and duration sorts, contextual total/facet consistency, and a
  cheaper/earlier/shorter relaxed result ranked after a full destination+stars
  match for all three explicit sorts. A ranking-version change invalidates a
  prior cursor. Existing strict, price and v1 tests passed.

## Timer

- `systemd-analyze verify systemd/neshan-tour-refresh.timer systemd/neshan-tour-refresh.service`: exit 0. It printed unrelated host-unit warnings for XFS and AnyDesk; no refresh-unit warning.
- `systemd-analyze calendar --iterations=4 '*-*-* 00/6:00:00'`: resolved to 12:00, 18:00, 00:00 and 06:00 UTC after the check.
- `loginctl show-user sapo -p Linger -p State`: `Linger=yes`, `State=active` during review. Post-boot activation itself was not exercised.
- The script's nonblocking `flock` remains in place; the timer/service templates
  have the correct three-agency description. These repository templates were
  not installed into the live user manager.

## Deployment boundary

The repository writer and reader expect `offer-search-7`; the running service
still reads `offer-search-6` per controller audit. This ranking change modifies
only query order and cursor identity, so it does not add a projection-version
increment. Deployment must privately stage an `offer-search-7` rebuild from the
current shared catalog before swapping the catalog and restarting the service.
No production latency, CPU or RSS measurements were taken; fixture test time is
not a production performance benchmark.

`openspec validate fix-reboot-tour-refresh-and-relaxed-ranking --type change --strict --no-interactive`,
`git diff --check`, and Python compilation of the changed modules all exited 0.
The change is ready for normal archive synchronization.

Normal archive synchronized both capability deltas. Post-archive
`openspec validate --specs --strict --no-interactive` passed 29/29 canonical
specs.

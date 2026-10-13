# Verification

## Scoped production refresh, 2026-10-13

The existing six-hour timer had refreshed Tahagasht and Arand but not Dalahoo. A read-only v2 catalog check before this run showed 855 Tahagasht and 22 Dalahoo current offer choices. The Dalahoo registry entry was Tours-enabled, no Maps job was running, the shared refresh lock was free, and the refresh service was inactive.

One authorized Dalahoo-only refresh ran against the production archive and catalog under the shared lock:

```sh
flock -n var/health/telegram-tours/refresh.lock env ARAND_TOURS_ENABLED=1 \
  .venv/bin/python -m travel_crawlers.agencies.dalahoo.cli crawl \
  --listed-only --max-tours 180 --max-requests 200 --seconds 600 --delay 0.8
```

The command exited 0. Its final event recorded **120 discovered, 120 saved, 0 skipped and 0 failed**. The three fresh primary listings contained 120 candidates, down from 137 in the preceding archive snapshot. The detail cache supplied 22 captures. The sitemap inventory remained cached; no full sitemap re-inventory ran. Qualification recorded 88 approved products and 5 pending review within the broader archive. The archive also contains 800 sitemap-only historical candidates; those were deliberately outside this routine refresh, so the 120 figure is not a claim of exhaustive site coverage.

The CLI measured **101 HTTP requests**, 6,177,925 decoded response bytes, **549.22 seconds elapsed**, 32.912 seconds process CPU and **93,224 kB VmHWM** for the fresh Python process. Peak active HTTP requests was 1, with a two-connection pool and a minimum 0.8-second request-start delay. The CPU and memory observations exclude Chrome and other system processes. There were no candidate failures and neither request nor work budget was exhausted. Because 549.22 seconds left little headroom under the manual 600-second limit, the scheduled command was set to 1,200 seconds after the run; its request cap and pacing are unchanged.

The post-run read-only v2 catalog check, with the Arand enable flag set, showed **Tahagasht 855, Dalahoo 92 and Arand 35** current offer choices. Dalahoo was `stale=false` and had no Dalahoo warning. The lower count than the previous day's 112–113 is consistent with the primary listing shrinking to 120 candidates; the refresh did not promote expired or sitemap-only pages to make up the difference. The local service remained active; unauthenticated loopback `GET /api/meta` returned HTTP 200. No authenticated live v2 HTTP call was made, because that would require private credentials. No Chrome tab or service was restarted.

## Verification commands

| Command | Result |
| --- | --- |
| `.venv/bin/python -m unittest tests.test_tour_refresh_deployment tests.test_dalahoo_sitemap tests.test_dalahoo_provider -v` | 47 tests passed |
| `.venv/bin/python -m unittest discover -s tests -v` | 470 tests run, 1 skipped, no failures |
| `openspec validate schedule-dalahoo-current-refresh --type change --strict --no-interactive` | Passed before the production refresh; rerun before archive |
| `git diff --check` | Passed |
| `curl --silent --show-error --output /dev/null --write-out '%{http_code}' http://127.0.0.1:8787/api/meta` | 200 |
| `systemctl --user list-timers neshan-tour-refresh.timer --no-pager` | Next activation: 2026-10-13 22:43:19 GMT |

The scheduled per-run caps are 180 listed candidates, 200 requests and 1,200 seconds, yielding an admission cap of **800 requests and 4,800 seconds over four six-hour runs per day**. These are hard ceilings, not expected traffic. Detail captures younger than 24 hours are reused; every run still checks the three primary listings. If the source grows beyond the cap or a run fails, Dalahoo reports `source_failed` while completed agencies retain their result. The next timer invocation reads the new script without a service restart.

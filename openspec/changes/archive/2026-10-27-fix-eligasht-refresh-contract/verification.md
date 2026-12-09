## Production-safe verification — 2026-10-27

The deployed failure was reproduced structurally: the scheduler sent 2,400 for
both limits while `Client` rejected values above 1,800. Shared constants now
drive scheduler, CLI, provider and transport. The no-network regression parses
the scheduler's exact argv and constructs `EligashtCrawler`; it also verifies
the remaining scheduled agency command shapes.

The Dalahoo warning was a bug in `search_v2`: it queried any failed checkpoint
in 24 hours even after a later complete `crawl_runs` row. The fix reads the
latest *completed* run. A running row cannot hide a previous partial result;
a later complete row clears the stale warning while checkpoint history stays.

Private rehearsal only: a read-only SQLite backup of production catalog was
used with `--copy-only`, a private archive and `ELIGASHT_TOURS_ENABLED=1`.
No service, live catalog, environment file or production archive changed.
The exact scheduler argv completed with status `refreshed`: 203/203 base
windows visited (70 positive, 100 empty, 33 pending, 0 failed), 170 products
and 21,554 Eligasht offers. It used 2,357 requests / 40,808,120 bytes, 41:03
wall time, 41.618 crawler CPU seconds and 421,756 KiB crawler VmHWM. Outer
refresh `/usr/bin/time` HWM was 434,076 KiB. Base used 1,940 requests / 36.1
MB / 1,795.219s; enrichment used 417 / 4.7MB / 605.078s.

Other copied-catalog offers were unchanged: Alibaba 20,603; Arand 168;
Dalahoo 1,044; Narvan 26; Tahagasht 1,512. The production journal's source
children were Arand 72,868 KiB, Dalahoo 80,588 KiB, Alibaba 90,504 KiB and
Narvan 99,288 KiB; Eligasht failed before collecting. Therefore the recorded
1.6 GB service cgroup peak is not attributable to an agency collector and is
consistent with the uninstrumented catalog/projection phase. This hotfix adds
no unsafe `MemoryMax`; the catalog batching proposal remains the required
follow-up.

- Focused refresh/search tests: 51 passed.
- Eligasht tests: 23 passed.
- Full baseline: 620 passed, 1 skipped.

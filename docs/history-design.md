# Local profile history

Opt in with serve --history. Each shared sampler has a random session ID. Only the process name is retained from its command to avoid storing credentials. The default file is data/history.sqlite3 under the working directory. Keep it private. Stack text can include source paths.

- sessions(id, pid, command, started_at, ended_at, label) identifies one sampler lifetime. The end is the last successfully saved window boundary.
- windows(id, session_id, started_at, duration_seconds, total_samples) records UTC start and requested sampling length, indexed by session/time and time.
- stacks(window_id, stack_text, count) merges duplicate paths in a window. No raw sample events are retained.

A bounded writer queue moves SQLite work off the event loop. Failed or backlogged writes are logged and may leave gaps. Reads use half-open UTC start ranges, up to 24 hours. Old windows expire on writes or explicit prune after seven days. The 500,000,000 byte main-file budget evicts oldest windows first. Automatic page reclamation returns freed pages. SQLite temporary journals require extra space.

## Planning estimate

At exactly two seconds, one PID gives 43,200 windows per day. At an assumed 20 distinct stacks averaging 500 UTF-8 bytes, stack text alone would need 432 MB/day before indexes and page overhead. This is a scenario, not a measurement. Seven days at that rate would exceed the cap. Actual retention depends on stack diversity and gaps.

## Windows measurement on 31 December 2026

The Administrator run of `python -m scripts.day20` used a fresh database and one Live viewer on port 8211. Four concurrent clients exercised /work and /health on the executor target on port 8205. The load process stayed up until collection ended. It stopped before printing a throughput summary.

| Measure | Result |
| --- | ---: |
| Wall time | 1,201.54 s |
| Live updates / stored windows | 388 / 388 |
| Sessions / stack rows | 1 / 17,895 |
| Samples summed independently from windows and stacks | 732,371 each |
| SQLite file including indexes | 22,863,872 bytes |
| Backend RSS at first / last update | 63.07 / 74.99 MB |
| Highest observed backend RSS | 77.25 MB |
| Mean backend CPU across updates | 2.34% of one logical processor |

SQLite quick_check returned ok. [Numeric observations](../evidence/day20/history.json) contain one process reading per update. CPU is the arithmetic mean of interval percentages. The readings exclude sampler children. Other local checks ran during part of the trial, so these numbers cannot isolate incremental history overhead.

The two-second sampling windows arrived every 3.10 seconds on average including processing. At the observed rate, 22,863,872 × 86,400 / 1,201.54 gives **1.64 GB per day** without eviction. At 43,200 windows per day and the observed 58,928 bytes per window, the estimate rises to 2.55 GB. Both projections use decimal units and assume similar stacks.

Seven days at the measured rate would require about 11.5 GB, too large for the local budget. History remains opt-in and the store evicts oldest windows at 500 MB, which projects to **about 7.3 hours** here. Seven days is the maximum age. The trial stayed below the cap, so the retention estimate is extrapolated. Small-budget tests exercise eviction. I kept the cap and sampling interval unchanged after measurement.

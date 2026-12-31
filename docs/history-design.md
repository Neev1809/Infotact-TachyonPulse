# Local profile history

Opt in with serve --history. Each shared sampler has a random session ID. Only the process name is retained from its command to avoid storing credentials. The default file is data/history.sqlite3 under the working directory. Keep it private. Stack text can include source paths.

- sessions(id, pid, command, started_at, ended_at, label) identifies one sampler lifetime. The end is the last successfully saved window boundary.
- windows(id, session_id, started_at, duration_seconds, total_samples) records UTC start and requested sampling length, indexed by session/time and time.
- stacks(window_id, stack_text, count) merges duplicate paths in a window. No raw sample events are retained.

A bounded writer queue moves SQLite work off the event loop. Failed or backlogged writes are logged and may leave gaps. Reads use half-open UTC start ranges, up to 24 hours. Old windows expire on writes or explicit prune after seven days. The 500,000,000 byte main-file budget evicts oldest windows first. Automatic page reclamation returns freed pages. SQLite temporary journals require extra space.

## Planning estimate

At exactly two seconds, one PID gives 43,200 windows per day. At an assumed 20 distinct stacks averaging 500 UTF-8 bytes, stack text alone would need 432 MB/day before indexes and page overhead. This is a scenario, not a measurement. Seven days at that rate would exceed the cap. Actual retention depends on stack diversity and gaps.

## Measurement protocol

Use a new isolated database, one viewer, steady traffic and default sampling for 1,200 seconds. Record elapsed time, file size, session/window/stack counts, backend CPU and resident memory. Multiply uncapped growth by 72 for an indicative day. If eviction occurs, report it and avoid treating capped growth as the write rate. Live measurements require Administrator access and are pending.

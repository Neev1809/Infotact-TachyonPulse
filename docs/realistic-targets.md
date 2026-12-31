# Realistic workload checks • Windows

These are newly written local integration workloads using real frameworks. They are not third-party production deployments. The baseline used Python 3.15.3 with [optional requirements](../requirements-realistic.txt) and `python -m scripts.check_targets`. Both /health and /work returned HTTP 200 on all five. The smoke test observed the following PIDs once. Always rediscover them after restarting.

| App | Port | Launcher → responding PID | What needs to be checked in a capture |
| --- | --- | --- | --- |
| [Inventory](../simulator/realistic/catalog/README.md) | 8201 | 33528 → 9556 | Async SQLite reads, background stock updates, export of 100,000 records. Inspect inventory and JSON encoding. |
| [aiohttp](../simulator/realistic/aio/README.md) | 8202 | 28764 → 39172 | Inspect score and its generator on the loop. |
| [Flask / Waitress](../simulator/realistic/wsgi/README.md) | 8203 | 22264 → 5032 | Inspect delivery on worker threads. No asyncio loop is expected in the request handler. |
| [Uvicorn workers](../simulator/realistic/workers/README.md) | 8204 | 35392 → supervisor 39520 → 18804 and 29260 | Compare parent and responding worker. The HTTP tests identified both workers on fresh connections. |
| [Thread pool](../simulator/realistic/pool/README.md) | 8205 | 38396 → 37072 | lookup sleeps in the executor. Check for false attribution to the loop. |

## Administrator run • 31 December 2026

[Trial output, original warnings and replay](../evidence/day20/target-results.txt) came from the operator-run [harness](../scripts/day20.py) on a new set of PIDs. Four load workers requested /work and /health. Each target produced a ten-second all-thread capture, an offline report and at least one Live update. All five original reports opened in offline Chrome and responded to zoom and reset. The values below use folded counts, which can exceed sampling ticks because multiple threads contribute. Live samples are from the first main-thread window.

| Target PID | Folded total | First Live | What the chart showed | Revised detector on that capture |
| --- | ---: | ---: | --- | --- |
| Inventory 39204 | 19,400 | 1,956 | inventory:44 included JSONEncoder.iterencode:263 | 8,588 JSON encode observations (44.27%) |
| aiohttp 18108 | 8,369 | 1,692 | score:12 covered 98.49% inclusive | 5,830 observations at its generator (69.66%) |
| Waitress 27292 | 49,030 | 1,996 | delivery:18 across four threads (32,907 combined) | No loop candidate, as expected |
| Worker 4080 | 16,888 | 1,678 | quote:16 at 42.47% inclusive | Generator at 29.17%. Two JSON encode observations (0.01%) are a possible false alarm |
| Executor 15796 | 46,640 | 1,820 | lookup:13 on executor workers while the loop polls | No loop candidate, as expected |

The listener on port 8204 was supervisor 28660. Its children were 26004 and 4080. The five-second parent attach succeeded but showed 4,805 observations waiting and 195 doing process health checks, without the request handler. Choose a PID returned by /work. Capture each worker separately for broader coverage.

All five pre-fix blocker lists were empty. The revised classifier recognizes standard JSON encoder leaves and a generator immediately below its owning function in loop context. This can flag normal work and cannot establish stall duration. The Live observations predate those changes. No thresholds were retuned. The [test excerpts](../tests/data/day20) preserve selected original paths and counts with thread IDs removed. No earlier Day 18 labelled corpus was present to rerun. The existing tests were retained.

### Watchdog boundary

All three health probes per app succeeded. No outage was observed. The harness separately invoked the recorder for a manual diagnostic. Four targets saved both thread and async views. Waitress saved its thread output but the async view exited 1 with `RuntimeError: AsyncioDebug section not available`. The original status was failed. Future occurrences of this exact mixed outcome are labelled partial, retaining both exit codes. No new automatic hang detection is claimed here.

Restricted Windows lookup initially raised `RuntimeError: GetExtendedTcpTable failed`. The command now reports that the listener table cannot be read. The unrestricted operator check on port 8204 listed the supervisor and both children. Raw dumps and private logs stay local.

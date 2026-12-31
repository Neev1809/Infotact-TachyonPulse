# Realistic workload checks • Windows

These are newly written local integration workloads using real frameworks. They are not third-party production deployments. The baseline used Python 3.15.3 with [optional requirements](../requirements-realistic.txt) and `python -m scripts.check_targets`. Both /health and /work returned HTTP 200 on all five. The smoke test observed the following PIDs once. Always rediscover them after restarting.

| App | Port | Launcher → responding PID | What needs to be checked in a capture |
| --- | --- | --- | --- |
| [Inventory](../simulator/realistic/catalog/README.md) | 8201 | 33528 → 9556 | Async SQLite reads, background stock updates, export of 100,000 records. Inspect inventory and JSON encoding. |
| [aiohttp](../simulator/realistic/aio/README.md) | 8202 | 28764 → 39172 | Inspect score and its generator on the loop. |
| [Flask / Waitress](../simulator/realistic/wsgi/README.md) | 8203 | 22264 → 5032 | Inspect delivery on worker threads. No asyncio loop is expected in the request handler. |
| [Uvicorn workers](../simulator/realistic/workers/README.md) | 8204 | 35392 → supervisor 39520 → 18804 and 29260 | Compare parent and responding worker. The HTTP tests identified both workers on fresh connections. |
| [Thread pool](../simulator/realistic/pool/README.md) | 8205 | 38396 → 37072 | lookup sleeps in the executor. Check for false attribution to the loop. |

## Verification boundary

For **each row**, live attach, recorded function names, flamegraph review, Live events, watchdog snapshots and false-alarm checks await the operator run. Parent attach behavior is also pending. No target profiling failure text is available yet. These HTTP observations alone cannot measure detection accuracy.

The user-run [trial harness](../scripts/day20.py) starts local services, uses the responding PID, generates four-worker traffic, collects all-thread folded profiles and attempts Live. It checks health three times. If health stays green it explicitly tests the recorder separately. A manual recording is not an automatically triggered outage. Inspect each private trial.log, report.html, live JSON and dump status under snapshots/day20-*. Review before sharing. The separate 20-minute run uses the pool workload and a new database.

The optional find helper lists listeners and descendants. Some children may be infrastructure processes. Check /work or /health for the actual request PID. Restricted Windows lookup initially raised `RuntimeError: GetExtendedTcpTable failed`. The command now reports that the listener table cannot be read. On an unrestricted check of idle port 8100 it reported `No visible TCP listener.`

The referenced Day 18 labelled set was absent. The existing detector tests remain intact. No rule change was made from HTTP evidence alone.

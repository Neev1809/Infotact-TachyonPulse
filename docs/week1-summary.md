# TachyonPulse | Week 1

**Neev Jain** | **Roll No. 2505047**

## What I built

**Target app.** A local FastAPI server exposes seven routes. The baseline and
health routes help compare the effects of blocking sleep, large JSON parsing,
CPU work, retained buffers and a separate worker thread.

**Load generator.** Concurrent asyncio workers share an HTTPX client, choose
routes by weight and report status counts, transport errors, throughput and
p50, p95 and p99 latency per route.

**Attach CLI.** The wrapper validates the PID, output folder and Windows
privileges before invoking Python 3.15's sampling profiler. It supports timed
pstats or collapsed profiles and one-off stack dumps. Both operations can
include worker threads.

## Windows run

The server ran in a fresh process. The load generator used the same venv.
The listening PID was 3384 for this run only.

```powershell
.\.venv\Scripts\Activate.ps1
python simulator/target_app.py
# Second PowerShell terminal
.\.venv\Scripts\Activate.ps1
python simulator/load.py --duration 90 --concurrency 10
```

On 18 December I ran `python scripts/capture_week1.py` in Administrator
PowerShell. The helper started a separate target and generated traffic with
the same settings. It completed these commands before the load was interrupted.

```powershell
python -m tachyonpulse attach --pid 35784 --duration 15 --out evidence/samples.txt
python -m tachyonpulse dump --pid 35784 --out evidence/snapshot.txt
python -m tachyonpulse attach --pid 35784 --duration 15 --format collapsed --all-threads --out evidence/stacks.txt
```

Do not reuse a historical PID. For a repeat, use the PID printed by the new server.

## Findings and limitations

The 90-second run completed 3,056 requests at 33.88 requests/second with
zero errors. All seven routes returned HTTP 200. Median latency was
295.91 ms on /block compared with 256.32 ms on /ok.

All 18 tests passed. The four manual failure cases returned nonzero codes
without tracebacks. A separate 200-request leak check retained 200 buffers
and increased RSS by 348,160 bytes. See [verification notes](week1-notes.md).

Both 15-second profiles reported 15,000 samples each. The captures show
block at the source line calling time.sleep, cpu, slow_json and worker threads.
There is no separately named time.sleep frame. The snapshot shows the main
thread decoding JSON. The later KeyboardInterrupt prevented a load summary
for PID 35784. Week 1 ended before the [later overhead audit](mid-review.md).
Week 2 plans include async task reconstruction and a static flamegraph
from collapsed stacks.

## Evidence inventory

- [evidence/leak.txt](../evidence/leak.txt) records process ID, request count and RSS.
- [evidence/load.txt](../evidence/load.txt) contains the full traffic summary.
- The original binary pstats capture stays local because it contains user paths. Use the tracked folded stacks for reports.
- [evidence/snapshot.txt](../evidence/snapshot.txt) contains the main thread dump.
- [evidence/stacks.txt](../evidence/stacks.txt) contains collapsed stacks by thread.

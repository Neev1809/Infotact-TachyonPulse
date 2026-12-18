# Week 1 verification on Windows

## CLI checks

The Python 3.15 venv returned exit code 0 for `python -m tachyonpulse --help`,
`python -m tachyonpulse attach --help` and `python -m tachyonpulse dump --help`.
The full suite passed 18 tests with one Starlette TestClient deprecation warning.

These are the final diagnostic lines from a normal PowerShell session.
PID 21132 was the running test driver. No case printed a traceback.

| Arguments after `python -m tachyonpulse` | Exit | Diagnostic |
| --- | ---: | --- |
| `attach --pid 99999999` | 1 | No process with PID 99999999. |
| `attach` | 2 | tachyonpulse attach: error: the following arguments are required: --pid |
| `attach --pid 21132` | 1 | Attaching needs Administrator rights. Reopen the terminal as Administrator. |
| `attach --pid 21132 --out nofolder/samples.txt` | 1 | Output folder does not exist: nofolder. Create it first. |

Previously, argument parsing rejected the missing output before checking the PID.
Attach now prints pstats by default. With an output file the default is binary
pstats even if the filename ends in .txt. For readable folded stacks use
`--format collapsed --out evidence/stacks.txt`. This forwards the official
`--collapsed` option. Both commands accept `--all-threads`.
See [the recorded profiler help](profiling-sampling-help.txt).

## Memory retention

The first sandbox attempt stopped at `RuntimeError: GetExtendedTcpTable failed`
during listener lookup. The retry identified a fresh Uvicorn process on port 8000
(PID 7044). After a health request, the client sent 200 sequential GET requests
to /leak over one HTTPX client. Every response succeeded and the reported
buffer count matched the request number from 1 through 200.

| psutil.Process(pid).memory_info().rss | Bytes |
| --- | ---: |
| Before | 61,829,120 |
| After | 62,177,280 |
| Change | +348,160 |

[Recorded output](../evidence/leak.txt). The global list retained 200 x 10,240 =
2,048,000 payload bytes. RSS measures resident process pages and can include
previously allocated space. The growing list demonstrates retention directly.
RSS alone cannot attribute growth to a specific allocation.

## End-to-end evidence

The [90-second run](../evidence/load.txt) against PID 3384 with ten workers
completed 3,056 requests at 33.88 requests/second. All returned HTTP 200.
The client saw 612 /block, 325 /cpu, 282 /slow-json and 316 /thread-work
responses. Median latency was 295.91 ms on /block and 256.32 ms on /ok.
These counts establish traffic only. The temporary target has stopped.

### Administrator capture on 18 December

The [capture helper](../scripts/capture_week1.py) profiled PID 35784.
The two attach commands printed these lines, respectively.

```text
Captured 15,000 samples in 15.00 seconds
Sample rate: 999.96 samples/sec
Error rate: 9.65

Captured 15,000 samples in 15.00 seconds
Sample rate: 999.97 samples/sec
Error rate: 13.13
```

Python's pstats reader loaded samples.txt and showed 5,065 direct samples
at target_app.py line 40 in block. The independent all-thread capture has
199 folded rows, including a stack ending in `target_app.py:block:40 5110`.
Line 40 calls `time.sleep(0.05)`. Neither file names a separate time.sleep
callee. The sleep frame in tasks.py belongs to thread_work.

The folded stacks include cpu, slow_json, main thread 35788 and worker
threads running busy_thread. The snapshot shows slow_json at line 47 and
ends in JSONDecoder.raw_decode. After all three files were saved, the load
generator reported `asyncio.exceptions.CancelledError` and `KeyboardInterrupt`.
The helper reported `KeyboardInterrupt` at `load.wait(timeout=110)`. There
is no throughput summary for this capture.

The earlier
[direct profiler capture](day2-attach-target.md) showed 99.5% direct samples
in IocpProactor._poll. It did not show the block handler in the reported rows.
The optional overhead comparison has not been run.

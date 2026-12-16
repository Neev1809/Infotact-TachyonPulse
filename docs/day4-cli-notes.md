# Day 4 CLI notes

## Supported commands

The wrapper runs the Python 3.15 `profiling.sampling` module with the current
virtual environment interpreter.

```powershell
python -m tachyonpulse attach --pid <PID> --duration 10 --out samples.pstats
python -m tachyonpulse attach --pid <PID> --duration 10 --out samples.pstats --async-aware
python -m tachyonpulse dump --pid <PID>
python -m tachyonpulse dump --pid <PID> --out snapshot.txt
```

`--async-aware` is available because it is listed by `profiling.sampling attach
--help`. The profiler documents `--output` as binary pstats output when used
with its default format, so a `.pstats` extension is less misleading than
`.txt` for attach output.

## Error handling

The CLI checks PIDs with `psutil.pid_exists`; it does not use `os.kill(pid, 0)`.
For a nonexistent PID, the observed profiler message was:

```
Tachyon cannot find the process: Process with PID '99999999' does not exist.
```

The wrapper reports this before starting the profiler as `No process with PID
99999999.` On Windows, an attach or dump also requires an Administrator
terminal.

## Load verification

With the target running, `python simulator/load.py --duration 15` completed
526 requests across all seven routes at 34.35 requests/second with zero errors.

```text
Latency by route (ms):
  /ok          p50= 260.61 p95= 371.32 p99= 478.60
  /block       p50= 295.71 p95= 475.87 p99= 588.34
```

## End-to-end attach result

Pending Administrator verification. The [Day 2 capture](day2-attach-target.md)
used the profiler directly and did not show `time.sleep`. The Day 4 wrapper
still needs a capture under load. Activate the venv in each terminal.

```powershell
# Terminal 1
python simulator\target_app.py
# Terminal 2
python simulator\load.py --duration 60 --concurrency 10
# Administrator PowerShell during traffic
$targetPid = Read-Host "Target app PID"
python -m tachyonpulse attach --pid $targetPid --duration 10 --out samples.pstats
python -m tachyonpulse dump --pid $targetPid
python -c "import pstats; pstats.Stats('samples.pstats').print_stats('target_app').print_callees('block')"
```

Once its output is available, record whether the profile file was created and
whether the dump or samples show `time.sleep` under the `/block` handler.

# Day 2 Tachyon attach test against target app

## Result

The Windows attach experiment completed successfully against the FastAPI target
application. The profiler was run from an Administrator PowerShell session
against the Python 3.15.3 target process.

The expected `time.sleep` call from the `/block` route did **not** appear in
this capture. Most samples were in the Windows asyncio proactor poll loop, so
this result is recorded as observed without attributing a cause.

## Working command

```powershell
python -m profiling.sampling attach 24284
```

## Captured output sample

```text
Captured 35,481 samples in 35.48 seconds
Sample rate: 1,000.00 samples/sec
Error rate: 0.21

nsamples  sample%  tottime (s)  cumul%  cumtime (s)  filename:lineno(function)
35246/35246    99.5       35.246   99.5       35.246  windows_events.py:781(IocpProactor._poll)
55/651           0.2        0.055    1.8        0.651  base_events.py:2079(BaseEventLoop._run_once)
42/163           0.1        0.042    0.5        0.163  events.py:94(Handle._run)
```

The profile was dominated by `IocpProactor._poll` (99.5% direct samples) and
did not include `time.sleep`, `block`, or `target_app.py` in its reported rows.

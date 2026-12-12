# Day 1 Tachyon attach test on Windows

## Result

The attach experiment succeeded on Windows. The profiler was run from an
Administrator PowerShell session against the TachyonPulse spin target running
in the same Python 3.15.3 virtual environment.

## Working command

```powershell
python -m profiling.sampling attach 31192
```

The command samples until the target exits or the user interrupts it with
Ctrl+C. For a bounded run, `-d SECONDS` can be used.

## Captured output sample

```text
Captured 92,110 samples in 92.11 seconds
Sample rate: 1,000.00 samples/sec
Error rate: 10.01

nsamples  sample%  tottime (s)  cumul%  cumtime (s)  filename:lineno(function)
80080/80462    96.6       80.062   97.1       80.462  spin.py:20(<module>)
1420/2133       1.7        1.420    2.6        2.133  spin.py:9(compute_batch)
564/712         0.7        0.564    0.9        0.712  spin.py:9(compute_batch.<locals>.<genexpr>)
```

The profile identified the expected `spin.py` module, `compute_batch`, and its
generator expression, confirming that attaching to the target process worked.

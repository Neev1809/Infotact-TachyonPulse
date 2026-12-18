# Async-aware sampling on Python 3.15.3

The [Python profiler reference](https://docs.python.org/3.15/library/profiling.sampling.html#async-aware-profiling)
and the local `python -m profiling.sampling attach --help` agree. On 18 December
the [help output](profiling-sampling-help.txt) described `--async-aware` as
"Enable async-aware profiling (uses task-based stack reconstruction)".

Thread stacks can end in the loop's scheduler. With asyncio loaded, the profiler
can follow await relationships and insert synthetic task markers. Attach defaults
to the currently running task. The official profiler's `--async-mode all` also
includes suspended tasks. A task waiting on I/O can then appear in many samples
without consuming CPU. The option cannot be combined with `--all-threads`.

## Comparison procedure

TachyonPulse already forwards `--async-aware` on attach. In the activated
Administrator PowerShell run `python scripts/capture_week1.py --compare-async`.
It runs two 15-second collapsed captures against one target during a 90-second
load run, using the same settings except for task reconstruction. The files
are evidence/baseline.txt and evidence/async.txt. Compare the callers leading
to target_app.py:block:40 and look for task markers. Traffic is randomized,
so a difference in sample count alone cannot establish a change in visibility.

The Week 1 all-thread capture ends one stack at block:40 with 5,110 samples.
That line calls synchronous time.sleep, which has no await boundary. The paired
Administrator run is pending. No change in the visibility of /block has been
established.

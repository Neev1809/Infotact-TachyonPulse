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

## Day 8 detection rules

Case 1 applies. Python 3.15's built-in task reconstruction is already exposed
on attach. The installed collector.py inserts `<task>` frames with task names.
CollapsedStackCollector in stack_collector.py prefixes thread IDs and emits
basename:function:line frames in caller-to-leaf order. Preserve the complete
path, including task IDs. The profiler supplies attribution, while the decision
that a call might block the loop is a heuristic.

For [the existing thread capture](../evidence/stacks.txt), require an event
loop frame such as BaseEventLoop._run_once or run_forever. For task captures
accept the task marker instead. Look for explicit synchronous time.sleep,
the simulator CPU calculation or synchronous JSON decoding. For a leaf in
target_app.py, inspect the local source line for a time.sleep call. This
assumes source and profile revisions agree. Never inspect arbitrary paths
from a profile. Ignore idle polling, asyncio sleep and standalone workers.

The observed stack suffix `target_app.py:block:40 5110` corresponds to
`time.sleep(0.05)` in this checkout. No separate time.sleep frame was
captured. The idle suffix `windows_events.py:IocpProactor._poll:781 169`
and standalone busy_thread samples are excluded. Percentages use all valid
folded weights, including worker samples. At 1 kHz the nominal interval
is 1 ms, but errors and multiple stacks per tick prevent treating these
weights as elapsed milliseconds.

For Day 8 use `python scripts/capture_week1.py --day8-smoke` in Administrator
PowerShell. It writes baseline-samples.txt and async-samples.txt during
60 seconds of traffic, then runs a short benchmark on the same server.

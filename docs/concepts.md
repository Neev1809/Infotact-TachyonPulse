# TachyonPulse review questions · working draft

These are rehearsal notes to check and rewrite in my own words. The [review evidence](final-review.md) separates observed results from project goals.

## Why does sampling usually cost less than tracing?

Tracing records events such as function calls and returns. A hot loop can produce millions of those events. Sampling checks the stack periodically, so the observation rate depends mainly on the chosen frequency. A short call can happen between checks. I use the benchmark to measure how much throughput changes on my machine.

## Why can one blocking call delay unrelated requests?

The event loop schedules many coroutines on one thread. When a handler calls time.sleep, that thread cannot advance another ready task until the call returns. Requests on the same loop can queue up. Another process or worker with its own loop may still respond. An awaited asyncio.sleep lets the loop run other tasks during the wait.

## How does an external profiler see a running stack?

Python's sampling profiler reads the running interpreter's memory and reconstructs the chain of active calls. By default execution continues during that read. The stack can change partway through, so some reads may fail or be inconsistent. The optional blocking mode trades a pause for consistency.

On Windows the [Python profiler manual](https://docs.python.org/3.15/library/profiling.sampling.html) specifies Administrator rights or SeDebugPrivilege. This project checks for Administrator rights. Saved evidence, reports and automated tests work without attaching to a service.

## What are frame pointers?

A native function can keep a stable reference to its stack frame. A profiler can follow the saved links back through callers. [PEP 831](https://peps.python.org/pep-0831/) and the [Python 3.15 release notes](https://docs.python.org/3.15/whatsnew/3.15.html#pep-831-frame-pointers-everywhere) describe the default on supported builds. Native libraries can break that chain. The flags used by every library on this laptop are (unverified). Our code delegates Python stack reading to the official profiler.

## How much does sampling cost?

The [earlier Live experiment](week3-live-notes.md) measured 2.76% throughput loss. The [Day 10 audit](mid-review.md) had 3.50% variation between controls. In the [final audit](../evidence/final/audit.md) the measured loss was −3.45% and control variation was 5.27%. That variation means we cannot claim a speedup or overhead below 2%. A lower sample rate can miss short calls and repeated attachment adds gaps.

## How do I read a flamegraph?

Start at the bottom and follow one stack upward from caller to callee. A wider frame means more sample weight passed through that function, including work in its children. Horizontal position groups paths together. It does not show when a call happened. Adding the widths of a parent and child would count shared samples twice.

## What does a folded stack contain?

The line `main;report;render 42` means the profiler assigned weight 42 to that call path. Each semicolon separates frames. Another path starting with main and report adds to those same parent totals. A weight of 42 alone tells me neither the number of invocations nor their duration in milliseconds.

## What can our detector get wrong?

I look for a task marker or a loop frame, then inspect the last frame for a synchronous operation. For the original simulator only, the normal mode can match a filename, function and line to a time.sleep call in the local source. A changed checkout can mislead that lookup. A busy callback can also be perfectly legitimate. In profile-only mode, a frequently sampled helper is a lead. If the native callee is missing, I cannot tell from that helper's name whether it slept, waited on a lock or computed something.

## Why match the Python minor versions?

The profiler needs to interpret CPython's internal data structures, which can change across releases. Python requires matching minor versions for attachment, so I run both processes with the project's Python 3.15 venv. If either interpreter is a prerelease, the exact version must match.

## Differential flamegraphs

In Compare, a frame's width shows the fraction of after samples following that path. Coral means its share rose beyond the filter, teal means it fell and grey means the change stayed within noise. Removed paths have no width, so check the table too.

A longer recording can collect twice as many samples without changing the workload. Dividing counts by each capture's total makes those shares comparable. A causal explanation remains unverified until the workload and code change have been checked independently.

## How does live streaming work?

The backend runs short captures in sequence. Each one ends before the next starts. It sends the latest flamegraph and likely blockers over one open WebSocket. Viewers watching the same PID share a sampler. Pausing freezes the display while new samples keep arriving.

The short view makes a sudden change easy to spot. The rolling view adds stack counts from recent completed windows, so one unusual window has less influence. Startup and cleanup leave gaps between captures.

## Why check the WebSocket Origin?

A page from another website can try to open a socket to a local server. The backend checks the browser's Origin against the dashboard addresses before starting a sampler. A program outside the browser can supply its own Origin, so this check cannot authenticate local programs. See the [OWASP WebSocket guidance](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html#origin-header-validation).

## When does an alert fire?

The [alert tests](../tests/test_alerts.py) follow each candidate path separately. Two consecutive windows at or above 20% activate the default rule. Three quiet windows clear it. The percentage counts sampled stacks, so it cannot tell me how long a particular request waited.

## How do search and export handle the same data?

The [filter tests](../dashboard/src/lib/filterTree.test.js) check that matching a parent and its child counts a stack once. Highlight keeps context and Filter keeps matching paths. Export includes the entire selected capture or current live window. The [report tests](../tests/test_report.py) check that hostile frame names stay text in the offline document.

## How can a frozen application still produce a snapshot?

The profiler runs in its own process. It can read Python frames without asking the target event loop to handle a request. During the demo the health endpoint timed out while the external thread dump still showed the sleep line. Access permissions and a running target are still required.

## How does a stuck thread differ from a hung event loop?

An event loop runs many requests on one thread. Blocking that thread delays every request it serves, including health checks. A separate worker can wait forever while the event loop keeps answering health checks. An all-thread dump can reveal that worker.

## Why wait for consecutive failures and a cooldown?

One slow response can be temporary. Waiting for another failure reduces false alarms. After a dump, the monitor waits for recovery before re-arming. A minimum time gap limits how often repeated outages can create files.

## References

- [Python 3.15 sampling profiler](https://docs.python.org/3.15/library/profiling.sampling.html) covers external reads, sampling versus tracing, blocking mode and version compatibility.
- [Python 3.15 asyncio development guide](https://docs.python.org/3.15/library/asyncio-dev.html) describes the event-loop thread and blocking code.
- [Recorded detector rules](week2-async-notes.md) and [folded evidence](../evidence/stacks.txt) show what this project can actually identify.

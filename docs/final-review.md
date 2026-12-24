# TachyonPulse final review

A slow API can spend most of its time waiting. I built a Windows tool to see where a running Python service spends its time, compare two versions and preserve evidence when the service stops answering. A wide bar is a place to investigate. The source code and a repeatable experiment help explain why it is wide.

## What the experiments support

| Claim | Status | Evidence and interpretation |
| --- | --- | --- |
| Attach to a running service without changing its code | Verified | [Attach trial](day2-attach-target.md) and [folded output](../evidence/stacks.txt). The external profiler and target used matching Python versions. |
| Profiling costs less than 2% throughput | Not verified | [Audit](mid-review.md) measured 597.32 baseline and 628.47 profiled requests/s. Apparent loss was −5.21% with 3.50% control noise. This cannot establish a speedup or an upper bound. [Live](week3-live-notes.md) measured 725.15 to 705.12 requests/s, a 2.76% loss. |
| Locate a blocking event-loop call | Partly verified | [Chaotic capture](../evidence/chaotic-samples.txt) places 5,353 of 13,638 samples at block:40. The detector associates this with sleep through source inspection and a loop heuristic. |
| Identify a hidden time.sleep from stacks alone | Not verified | [Blind trial](mid-review.md) located fetch_page:13 at 92.44%. The native sleep was absent. Reading the helper confirmed the cause. |
| Detect a regression between commits | Partly verified | [Controlled versions](week3-diff-notes.md) tripled loop work. compute_score self share grew from 35.08% to 63.21% (+28.13 percentage points). Users supply two comparable captures. There is no automatic Git bisect or proof of latency change. |
| Stream every two seconds | Partly verified | [Timing](../evidence/live-timing.json) shows 27 gaps averaging 2.251396 s. Each capture lasts two seconds. Startup and detach add time. [Live notes](week3-live-notes.md) record reconnecting after a restart. |
| Share work per PID and retain rolling history | Verified | [Session tests](../tests/test_live.py) and [two-client experiment](week3-live-notes.md). The 30-second view includes completed windows with gaps. |
| Alert on sustained blocking | Verified | [Experiment](week4-notes.md) at 20% for two consecutive windows alerted after about 5.3 s. Three quiet windows clear it. [Rule tests](../tests/test_alerts.py) |
| Save one snapshot per health outage | Verified | [Two 25-second freezes](week4-notes.md) produced one incident each, saved after 7.45 and 5.02 seconds. [Thread dump](../evidence/hung-sample.txt) shows freeze:37. |
| Find every stuck worker by polling health | Not verified | [Worker test](week4-notes.md) kept health green while a worker waited on a lock. Inspect all threads separately. |
| Search and export Single, Compare and Live | Verified | [Browser observations](../evidence/day15-checks.md), [search tests](../dashboard/src/lib/filterTree.test.js) and [HTML tests](../tests/test_report.py). The standalone graph uses inline JavaScript with zoom and reset. |
| Install and build from scratch | Verified | [Clean clone log](../evidence/day15-checks.md). New Python 3.15 environment, pip check, 107 Python tests, npm install, four dashboard tests, lint and production build passed. No manual dependency edits. |
| Run the demo and stop its children | Partly verified | [Demo log](../evidence/demo-check.txt). Interactive input stalled and closing the original supervisor left services behind. Recovery succeeded. Timed shutdown checked 17 processes and left none. Keypress shutdown remains unconfirmed. |

## Review walkthrough

1. Start the [demo](../README.md#one-command-demo) in Administrator PowerShell. Say “This target already runs ordinary FastAPI endpoints. The profiler attaches from outside.” Choose Y at the watchdog prompt.
2. Open Live, connect to the printed target PID and select the alert. Say “This wide path ends in /block. The source line confirms a synchronous sleep inside an async route.” Filter by block and export.
3. Open Snapshots once the freeze has started. Say “The watchdog monitors a second application. Its health checks failed twice. The thread dump caught a 25-second sleep.” Contrast the [healthy wait](../evidence/hang-normal.txt).
4. Compare demo-before.txt with demo-after.txt. Say “The function gained 28.13 percentage points of self samples. I'd check request latency before deciding how much slower the service is.”
5. Press a key at the final prompt and check for an empty PID list. Show the overhead result and explain the control noise.
6. **Fallback if elevation or attach fails** — open local copies of [the saved profile](../evidence/report-chaotic.html), [the comparison](../evidence/report-diff.html) and [the attached dump](../evidence/report-hung.html). Zoom into block:40, read the regression row, then find freeze:37. The attachment is a separate incident. The [alert screenshot](../evidence/live-alert.png) illustrates the live step.

## Why I built it this way

- [Official profiler wrapper](../tachyonpulse/sampler/attach.py) delegates interpreter-specific memory reads to CPython. Matching minor versions and Windows privileges still matter.
- [Shared sampler](../tachyonpulse/server/live.py) avoids attaching again for every tab. Slow viewers can miss intermediate windows because only the newest pending update is kept.
- [Normalized comparison](../tachyonpulse/diff/engine.py) divides each count by its own capture total. This accommodates differing counts. A different traffic mix still invalidates a comparison.
- [Watchdog](../tachyonpulse/watchdog.py) waits for repeated failures, recovery and a cooldown to reduce false alarms and duplicate dumps. Thread and async views are sequential, so the async view can miss the sleep.
- [Local API](../tachyonpulse/server/app.py) restricts browser origins. Process lists and stack data are sensitive. Keep it on loopback and redact exports before sharing.

## Failures and next steps

Results cover one Windows machine. A shared load client approached saturation. The [first live benchmark](../evidence/live-overhead-incomplete.json) stopped on malformed data. After the parser fix, six invalid rows were excluded across 45 windows. Missing observations, short captures and heuristic matches can bias conclusions. The [early CLI notes](day4-cli-notes.md) and [sampling audit](mid-review.md) give the historical context.

I would move load generation to another machine, repeat paired trials with latency percentiles, measure how skipped rows affect attribution, and test automatic cleanup after abrupt console closure. I would also validate more real applications before expanding the detector's rules.

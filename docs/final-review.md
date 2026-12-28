# TachyonPulse final review

A slow API can spend most of its time waiting. I built a Windows tool to see where a running Python service spends its time, compare two versions and preserve evidence when the service stops answering. A wide bar is a place to investigate. The source code and a repeatable experiment help explain why it is wide.

## What the experiments support

**December 28 checks.** [Current evidence](../evidence/final/README.md) includes the initial 107-test run, 110 tests after the prompt fix, four dashboard tests, a clean build, offline reports, fresh captures, the audit and three demo runs.

| Claim | Status | Evidence and interpretation |
| --- | --- | --- |
| Attach to a running service without changing its code | Verified | [Administrator run](../evidence/final/administrator.txt) attached externally to PIDs 8 and 26056. Each 15 s capture requested 15,000 samples. Profiler error rates were 11.01% and 2.49%. |
| Profiling costs less than 2% throughput | Not verified | [All rounds](../evidence/final/audit.md) averaged 808.80 baseline and 836.73 profiled requests/s. Signed loss was −3.45% with 5.27% A/A variation. The control variation exceeds the goal. |
| Locate a blocking event-loop call | Partly verified | [Chaotic capture](../evidence/final/chaotic-samples.txt) places 4,584 of 13,349 samples at block:40 (34.34%). The source line identifies time.sleep. Loop attribution remains heuristic. |
| Identify a hidden time.sleep from stacks alone | Not verified | [Mystery replay](../evidence/final/analysis.txt) found no named blocker. Profile-only ranked fetch_page:13 at 13,924 of 14,626 samples (95.20%). The native sleep is absent. |
| Detect a regression between commits | Partly verified | [Two controlled versions](../evidence/final/analysis.txt) produced 17,436 and 18,288 valid samples. compute_score rose from 35.44% to 62.30% (+26.86 percentage points). This checks relative share between supplied versions, without automatic commit selection or latency attribution. |
| Stream every two seconds | Partly verified | [29 windows](../evidence/final/live.jsonl) spanned 61.697 s. The 28 server timestamp gaps averaged 2.203 s (about 2.17–2.23 s). The requested two seconds covers sampling only. Browser latency was not measured. |
| Share work per PID and retain rolling history | Partly verified | [Session tests](../tests/test_live.py) and [two-client experiment](week3-live-notes.md). The 30-second view includes completed windows with gaps. |
| Alert on sustained blocking | Verified | [Live events](../evidence/final/live.jsonl) show time.sleep active at window 2. Load ended by window 17 and the alert cleared at window 19. No rejected rows were reported. |
| Save one snapshot per health outage | Verified for one simulated outage | [Automatic demo](../evidence/final/watchdog.txt) logged 11 timeouts during a 25 s freeze. One dump followed timeout 2 and showed hang_app.py:37 calling time.sleep(25). Health recovered and the watchdog re-armed. All 17 demo processes exited. |
| Find every stuck worker by polling health | Not verified | [Worker test](week4-notes.md) kept health green while a worker waited on a lock. Inspect all threads separately. |
| Search and export Single, Compare and Live | Partly verified | [Browser observations](../evidence/day15-checks.md), [search tests](../dashboard/src/lib/filterTree.test.js) and [HTML tests](../tests/test_report.py). The standalone graph uses inline JavaScript with zoom and reset. |
| Install and build from scratch | Verified | [Fresh checkout](../evidence/final/clean-install.txt) at 9b534cd passed pip check, 110 Python tests, four dashboard tests, lint and production build. The initial temporary directory was inaccessible. An isolated clone under the ignored snapshots directory worked without dependency edits. |
| Run the demo and stop its children | Verified for normal exit | [Two interactive rehearsals](../evidence/final/rehearsals.txt) took 118.85 s and 78.06 s. Both connected Live and exited with code 0. Each checked 13 processes. No new Python, Uvicorn or Node processes or listeners on the six review ports remained. Both skipped the optional freeze. Abrupt console closure remains a risk. |
| Render reports offline | Verified | All four local HTML pages rendered with Chrome offline. No external requests or page exceptions were observed. Report tests passed. |

## Final verification checklist

Run from the checkout root using the project environment. The private review runner uses an isolated source export with empty evidence paths, leaving historical measurements intact.

- **Audit and attach.** Run `python scripts/day10.py all` inside the export. Keep smoke, default and any conditional 250 Hz JSON, including all controls. Inspect both 15 s captures with `python -m tachyonpulse blockers --input evidence/chaotic-samples.txt` and the equivalent mystery file. Compare profile-only output with the source lines.
- **Regression.** Run `python simulator/regression_demo/capture.py` and `python -m tachyonpulse diff evidence/demo-before.txt evidence/demo-after.txt`. Check compute_score direction, sample counts and noise labels.
- **Live.** Subscribe to /ws/live on the target PID using the default server. Record at least 60 s of server timestamps, sequence numbers and alerts. Use 35 s of /ok and /block traffic then idle. Inspect successive gaps and active to cleared transitions. Run `python -m pytest tests/test_live.py tests/test_alerts.py` for sharing and history.
- **Watchdog and cleanup.** Run `.\scripts\demo.ps1` twice in fresh Administrator PowerShell sessions. Record time, remaining PIDs and port ownership. For a guaranteed freeze attempt, run `.\scripts\demo.ps1 -Automatic` and check the new dump for freeze:37 and the watchdog log for recovery.
- **Reports and UI.** Check offline rendering, run `python -m pytest tests/test_report.py tests/test_server.py` and dashboard `npm test`. Exercise filter, reload and export in Single, Compare and Live before claiming full browser coverage.
- **Install.** Clone the final commit into a new folder, create a Python 3.15 venv, install requirements, run pip check and pytest, then npm install, test, lint and build in dashboard.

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

## What I would do next

Results cover one Windows machine. A shared load client approached saturation. The [first live benchmark](../evidence/live-overhead-incomplete.json) stopped on malformed data. After the parser fix, six invalid rows were excluded across 45 windows. Missing observations, short captures and heuristic matches can bias conclusions. The [early CLI notes](day4-cli-notes.md) and [sampling audit](mid-review.md) give the historical context.

I would move load generation to another machine, repeat paired trials with latency percentiles, measure how skipped rows affect attribution, and test automatic cleanup after abrupt console closure. I would also validate more real applications before expanding the detector's rules.

# Live profiling on Windows

## Sampling decision

I checked the [Python 3.15 sampling manual](https://docs.python.org/3.15/library/profiling.sampling.html), our [saved help](profiling-sampling-help.txt) and fresh `python -m profiling.sampling attach --help`. The built-in `--live` option draws an interactive terminal display with keyboard controls. It offers no documented line-by-line feed of folded windows. A completed `--collapsed` capture gives us the same semicolon-separated frames and counts as saved profiles.

I chose sequential captures with `--duration 2 --collapsed --output FILE` at the default sampling rate. One child finishes and detaches before the next starts. Each new interpreter, attach, file read and cleanup adds cost and leaves a gap in observation. Two seconds describes capture duration. Measure actual delivery intervals separately. The rolling view includes snapshots completed within the last 30 seconds, so it can cover less than 30 seconds of sampled execution.

## Running service check

The existing suite passed all 64 tests before implementation. In the updated project, the loopback server returned HTTP 200 for flamegraph, blockers, diff and processes. Running without Administrator rights printed a warning. A nonexistent PID produced a final ended message.

The backend allows up to three PIDs and six viewers per PID. Each viewer keeps only the newest pending message. The last departure cancels the sampler and waits for child cleanup. The default origins are http://localhost:5173 and http://127.0.0.1:5173. Set TACHYON_ORIGINS to a comma-separated list before startup to replace them. Leave TACHYON_ALLOW_MISSING_ORIGIN unset unless explicitly allowing clients without Origin for local testing (value 1). An Origin check protects against other web pages, but local software can supply that header.

## Live dashboard experiment

I started the unmodified simulator on 127.0.0.1:8000 (PID 20716) and ran `python simulator/load.py --duration 300 --concurrency 10`. The Administrator backend used a 2 s window and 30 s history. A second client, `python -m benchmarks.live 20716 timing`, recorded server timestamps while the browser watched the same process.

| Measurement | Observed |
| --- | ---: |
| Snapshots | 28 |
| First to last | 60.787696 s |
| Mean of 27 gaps | 2.251396 s |
| Minimum | 2.218078 s |
| Maximum | 2.310533 s |

The average gap was 251 ms longer than the requested capture. These are server timestamp differences, so they do not measure network or browser rendering latency. See [raw timestamps and gaps](../evidence/live-timing.json).

All 28 windows flagged time.sleep at target_app.py:block:40. The chart shows the sampled Python caller. The blocker panel uses the simulator source to name the native sleep function. Selecting Last 30 s combined recent counts. Pause held snapshot 8 at 14,425 samples and Resume jumped to snapshot 10 at 18,075. Search and zoom on block:40 persisted through snapshot 12. When the selected path disappears from a window the chart falls back to the full tree.

![Rolling live profile with the blocking route highlighted](../evidence/live-dashboard.png)

The operator restarted the Administrator backend (PID 33336 to 18180) with the dashboard open. The page kept snapshot 70 on screen while showing reconnect delays of 2 and 5 seconds. It returned to Live at snapshot 2 without a click. The client makes at most three attempts after 1, 2 and 5 seconds. A longer outage requires Connect.

I closed the browser tab during capture after the timing client had finished. Windows reported zero Python children of the backend and the Administrator process list contained zero profiling.sampling commands. The automated suite also verifies that disconnect kills a running test child. The dashboard uses the installed d3-flame-graph update method and restores zoom by frame path.

The five-minute mixed load completed 10,677 requests (35.58 requests/s), including 2,118 on /block, with zero request errors. Median latency was 292.02 ms on /block and 246.35 ms on /ok.

After the throughput experiment I entered the same PID manually and received fresh live snapshots. Stopping the target left the last chart visible and re-enabled Connect. The page stayed at “Ended · PID 20716 exited or was not found.” without reconnecting.

## Informal live overhead check

I waited for mixed traffic to finish and closed the dashboard subscription. I ran `python -m benchmarks.live 20716 overhead` on the same laptop with the same target. The script reuses the Day 10 load generator and summary calculation. Ten workers alternate /ok and /health after a 10-second warm-up. Three pairs of 30-second measurements run in baseline/live, live/baseline and baseline/live order. Each live measurement starts at the first snapshot and the socket stays open until at least 30 seconds of timestamp gaps have accumulated. The backend uses 2-second captures, 30-second history and default sampling. This includes WebSocket delivery to the script and excludes browser rendering.

**Interrupted attempt.** The [first pair](../evidence/live-overhead-incomplete.json) measured 712.14 baseline and 704.43 live requests/s. The next live arm stopped with `RuntimeError: Expected folded text (stack count). Capture using --format collapsed --out FILE.` The temporary output had already been cleaned up, so the exact reason for the invalid window is unknown. The strict importer had rejected the whole window. Live mode now counts and skips invalid rows, displays a warning, and fails if no usable rows remain. Saved-file validation is unchanged. After the operator restarted the backend, I started a fresh three-pair run with identical settings. The interrupted run is kept separately.

| Pair | Order | Baseline requests/s | Live requests/s | Invalid rows skipped |
| --- | --- | ---: | ---: | ---: |
| 1 | Baseline first | 727.06 | 714.10 | 1 |
| 2 | Live first | 728.78 | 701.57 | 2 |
| 3 | Baseline first | 719.61 | 699.68 | 3 |
| Mean | | 725.15 | 705.12 | |
| Sample standard deviation | | 4.87 | 7.84 | |

The [completed run](../evidence/live-overhead.json) measured **2.76% degradation**, above the 2% goal. I calculated 100 × (baseline mean − live mean) / baseline mean. Each live arm recorded 15 snapshots. Six invalid rows were excluded across those 45 snapshots. The sample weight of those rows is unknown.

This small informal comparison is separate from the official audit. It has three pairs and no A/A control. Client CPU ranged from 97.1% to 98.8% of a logical processor. The target, client and server competed on the same laptop. A longer interval could reduce attach frequency at the cost of slower updates. That setting was not tested.

## Week 3 summary

The dashboard supports a single profile, [before/after comparison](week3-diff-notes.md) and live monitoring. Multiple viewers share captures. Search, zoom, pause, reconnect and target exit were exercised in the browser. All 83 Python tests passed, along with dashboard lint and build checks.

Live updates averaged 2.25 seconds apart. Repeated attachment creates gaps, blocker names may rely on source inspection and the measured throughput cost exceeded the goal. Week 4 work remains for hung-process snapshots, search filtering polish, blocker alerts and dashboard export.

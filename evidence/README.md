# Evidence index

On 2 January 2027 the [async example](async-tasks.txt) captured actual nested tasks in CPython run mode. It contains 820 folded observations. See [detector results](../docs/detector-quality.md) and [regression checks](../docs/final-regression.md). Raw Gecko files and local machine paths stay outside Git.

For the December 28 checks see [final verification](final/README.md). The [offline pack](fallback/README.md) groups the recorded demo materials.

Dates refer to the December 2026 project record. Open the HTML files locally after downloading them. Profiles describe the workload used for each capture. The reviewed dump examples omit personal home paths. Private working snapshots and the early binary pstats file stay out of the checkout.

| Date | File | How it was produced and what to inspect |
| --- | --- | --- |
| Dec 17 | [leak.txt](leak.txt) | Simulator leak experiment with 200 GET requests to /leak. Check memory growth. |
| Dec 17 | [load.txt](load.txt) | Mixed 90-second load run with 3,056 requests. Check response and throughput totals. |
| Dec 18 | [snapshot.txt](snapshot.txt) | Thread dump from the early attach trial on PID 35784, with the home prefix redacted. |
| Dec 18 | [stacks.txt](stacks.txt) | Fifteen-second collapsed capture. Each line ends in a sample count. |
| Dec 20 | [chaotic-samples.txt](chaotic-samples.txt) | Mixed load, 15 seconds on PID 21544. Look for block:40. |
| Dec 20 | [mystery-samples.txt](mystery-samples.txt) | Blind 15-second capture of PID 9900. Look for fetch_page:13. |
| Dec 20 | [mystery-flamegraph.jpg](mystery-flamegraph.jpg) | Dashboard rendering of the mystery capture before source confirmation. |
| Dec 20 | [overhead-smoke.json](overhead-smoke.json) | Short benchmark trial to check the measurement procedure. |
| Dec 20 | [overhead-results.json](overhead-results.json) | Six paired baseline/profiled trials and four baseline/control trials. See the [audit](../docs/mid-review.md). |
| Dec 21 | [demo-before.txt](demo-before.txt) | Twenty-second baseline captured by the regression simulator. |
| Dec 21 | [demo-after.txt](demo-after.txt) | Matched twenty-second run with extra compute_score work. |
| Dec 21 | [demo-diff.html](demo-diff.html) | Earlier diff engine output comparing those two profiles. |
| Dec 21 | [demo-dashboard.png](demo-dashboard.png) | Screenshot of the dashboard comparison for the same pair. |
| Dec 22 | [live-dashboard.png](live-dashboard.png) | Browser screenshot while subscribed to the running simulator. |
| Dec 22 | [live-timing.json](live-timing.json) | Second WebSocket client recorded server timestamps over about one minute. |
| Dec 22 | [live-overhead-incomplete.json](live-overhead-incomplete.json) | First pair before the importer stopped the live experiment. Excluded from the completed run. |
| Dec 22 | [live-overhead.json](live-overhead.json) | Three fresh throughput pairs after updating the live importer. |
| Dec 23 | [hang-normal.txt](hang-normal.txt) | All-thread dump while the hang app answered health checks. |
| Dec 23 | [hung-sample.txt](hung-sample.txt) | Reviewed watchdog dump during a 25-second freeze. Compare with the healthy thread. |
| Dec 23 | [hung-sample.json](hung-sample.json) | Watchdog metadata from the same incident. |
| Dec 23 | [live-alert.png](live-alert.png) | Live browser screenshot after sustained /ok and /block traffic triggered an alert. |
| Dec 24 | [report-chaotic.html](report-chaotic.html) | CLI report generated from chaotic-samples.txt. Click a frame to zoom. |
| Dec 24 | [report-diff.html](report-diff.html) | CLI report from demo-before.txt and demo-after.txt using --compare. |
| Dec 24 | [report-hung.html](report-hung.html) | CLI report attaching hung-sample.txt to the chaotic profile. These are separate processes. |
| Dec 24 | [report-screenshot.png](report-screenshot.png) | Full browser screenshot of the chaotic report after resetting zoom. |
| Dec 24 | [demo-check.txt](demo-check.txt) | PowerShell run notes, selected watchdog events and independent process cleanup check. |
| Dec 24 | [day15-checks.md](day15-checks.md) | Clean installation, interactive dashboard checks and restricted-network report observations. |

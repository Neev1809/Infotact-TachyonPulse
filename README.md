# TachyonPulse

**December 28 verification in progress.** The [current checks](evidence/final/README.md) cover tests, the dashboard build, offline rendering and saved captures. Live features and installation instructions below describe earlier trials. See the [review checklist](docs/final-review.md#final-verification-checklist) for pending confirmations and the [fallback](docs/fallback.md) for a recorded demonstration.

TachyonPulse helps you investigate slow or unresponsive Python services on Windows. Attach to a running process, see which call paths appear most often, compare two captures, or save a stack dump when a health check stops responding. The target needs no instrumentation.

![Live alert with the blocking frame selected](evidence/live-alert.png)

## Start with saved data

Download [the sample report](evidence/report-chaotic.html) and open it locally in a browser. Follow the wide `block` frame to see where 5,353 of 13,638 samples ended. Click a frame to zoom and use Reset zoom to return. The report contains its own JavaScript and CSS. See the [evidence index](evidence/README.md) for the comparison and hang examples.

## Install on Windows

Tested on Windows 11 with CPython 3.15.3, Node.js 22.23.4 and npm 10.9.9. Use the same Python minor version for the profiler and target. Start in the checked-out repository root in PowerShell.

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --disable-pip-version-check --no-cache-dir -q -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest tests/ -q --tb=short
Set-Location dashboard
npm install --no-fund
npm test
npm run lint
npm run build
```

### One-command demo

Open **Administrator PowerShell** in the repository root for Windows attach and dumps. Leave ports 8000, 8003, 8100 and 5173 free.

```powershell
./scripts/demo.ps1
```

Open [the dashboard](http://localhost:5173/), choose Live, enter the printed target PID and connect. Select the alert to locate `/block`. Press Y in PowerShell within 60 seconds to freeze the separate hang app for 25 seconds, or N to skip. Check Snapshots for the dump. At the final prompt press a key to stop. Keep the terminal open during cleanup.

If console input fails, the prompts now time out. For a hands-free run use the **-Automatic** switch. It includes the freeze and stops 15 seconds after recovery. Check the final list of remaining PIDs. [Timed cleanup was tested](evidence/demo-check.txt). Closing the console early can leave services running.

### Manual startup

Use separate PowerShell windows from the root. Activate the environment in each Python window with `.\.venv\Scripts\Activate.ps1`. Run the backend as Administrator for Live. Use the PID of the Python process listening on 8000.

1. Start the target with `python simulator/target_app.py`.
2. Start the backend with `python -m tachyonpulse serve` on port 8100.
3. In the dashboard folder run `npm run dev -- --host localhost --port 5173 --strictPort`.
4. Generate traffic with `python simulator/load.py --duration 300 --concurrency 10`. This mixed workload includes a deliberate memory leak. Stop the simulator after testing.

Press Ctrl+C in each manual window to stop its service.

## Investigate a capture

- **Single** shows a flamegraph and likely event-loop blockers. Width represents sample share. Self counts samples ending at a frame and inclusive counts samples passing through it.
- **Compare** shows changes in normalized shares. Check [the regression experiment](docs/week3-diff-notes.md) before interpreting a change as a slowdown.
- **Live** streams successive captures over a WebSocket, maintains a rolling view and flags sustained blockers. [Timing and reconnect results](docs/week3-live-notes.md) document delivery gaps.
- **Search** with / and clear with Esc. Highlight keeps context. Filter hides unrelated stacks. Use case sensitivity, a bounded regular expression or a minimum share. The URL retains the settings. Export report includes the selected data, independent of search. [Browser checks](evidence/day15-checks.md)
- **Snapshots** lets you search saved dumps. The [watchdog experiment](docs/week4-notes.md) explains the difference between a frozen loop and a stuck worker.

Rebuild a report from folded stacks without attaching. This replaces the example HTML.

```powershell
.\.venv\Scripts\python.exe -m tachyonpulse report --input evidence/chaotic-samples.txt --pid 21544 --duration 15 --out evidence/report-chaotic.html
```

![Before and after comparison](evidence/demo-dashboard.png)

## Architecture and project structure

```text
simulator/ or running CPython process
    ↑ external attach or dump through profiling.sampling
tachyonpulse/sampler/ ← CLI or server/live.py (one sampler per PID)
    ↓ folded stacks                   ↓ snapshots over WebSocket
flamegraph.py + blocker/ + diff/ → server/app.py ↔ dashboard/ (React + Vite)
    ↓                                  ↓ POST /api/report
report.py ← CLI or API → standalone interactive HTML
watchdog.py → health checks → thread and async dumps → snapshots/ → API
```

The CLI lives in `tachyonpulse/cli.py`. See `scripts/` for demo and capture helpers, `benchmarks/` for measurements, `tests/` for Python checks and `dashboard/src/lib/` for search tests. [Final review](docs/final-review.md) connects the design to the saved results.

## Limits and safe use

The [December 28 audit](evidence/final/audit.md) measured 808.80 baseline and 836.73 profiled requests/s at 1 kHz. Apparent loss was −3.45%, with 5.27% variation between unprofiled controls. Neither a speedup nor overhead below 2% is established. Ten workers alternated /ok and /health on the same Windows laptop as the server. After a 10 s warm-up, six baseline/profiled pairs and four control pairs reversed order on alternating rounds, with 30 s per arm. Client CPU reached 99.2% of one logical processor. This limited workload cannot predict production overhead. The separate [historical Live experiment](docs/week3-live-notes.md) measured 2.76% loss.

- Windows only in testing, on one machine. External sampling can miss short calls. Percentages describe observations, not exact durations. **Overhead below 2% remains unverified.**
- Blocker detection is heuristic. The simulator sleep label uses local source. A hidden call can appear only as its caller. Health checks can miss stuck workers.
- Keep the service on loopback. WebSockets check the browser Origin against the local dashboard allowlist. This provides no user authentication. Only profile processes you are authorized to inspect.
- Reports, URLs, screenshots and dumps can expose names, source lines and paths. Review before sharing. Raw snapshots stay local.

[MIT licence](LICENSE)

# TachyonPulse

[![CI](https://github.com/Neev1809/Infotact-TachyonPulse/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Neev1809/Infotact-TachyonPulse/actions/workflows/ci.yml)

**0.9.0** · [Release notes](docs/release-notes-0.9.0.md) · [Regression checks](docs/final-regression.md) · [Current status](docs/status-audit.md) · [Architecture](docs/architecture.md)

For a demo without Administrator rights, open **Single profile** and choose chaotic-samples.txt. Select the widest blocker bar to highlight its path. The top-down graph starts at the root. Choose **Async → Open recorded example** and select demo-report to locate the mystery handler. The recording comes from actual local coroutines. See [timing and detection limits](docs/detector-quality.md).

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
Set-Location ..
```

### Serve the packaged dashboard

Build the frontend first as above. Activate the project environment in the repository root. For a non-editable installation use:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install .
tachyonpulse serve --history --port 8210
```

Open [the local dashboard](http://127.0.0.1:8210/). No Node server is needed at runtime. The default port is 8100. The optional `--open` switch asks the browser to open at startup. If the dashboard is missing, rebuild and reinstall. The server uses evidence/, snapshots/ and data/ in its starting directory. Installed copies do not bundle personal profiles. Use an Administrator terminal for Live on Windows.

For development, `python -m pip install -e ".[dev]"` provides the console command and test tools. Rebuild frontend assets after editing the React code. The Vite dev server proxies API and WebSocket traffic to port 8100. If starting Vite manually, set TACHYON_ORIGINS on the backend to the exact local Vite origin (for example http://localhost:5173). The guided demo sets this automatically.

### Find workers and review history

The [optional workloads](docs/realistic-targets.md) use `python -m pip install -r requirements-realistic.txt`. Run `python -m scripts.check_targets` to check five local HTTP services without attaching. During the two-worker test, `python -m tachyonpulse find --port 8204` listed the supervisor and children. Confirm the worker PID through /work or /health before profiling.

Recording is opt-in. With `--history`, connect a Live viewer, then select History and refresh to view saved sessions. Choose UTC start and end times, or enable Compare two ranges. Each range includes its start and excludes its end. Run `tachyonpulse history list` to inspect sessions. **Deletion:** `tachyonpulse history prune --days 7` permanently removes older windows. The default [local store](docs/history-design.md) expires old records on writes and evicts the oldest windows at its size limit. Keep data/ private.

### One-command demo

Open **Administrator PowerShell** in the repository root for Windows attach and dumps. Leave ports 8000, 8003, 8100 and 5173 free.

```powershell
./scripts/demo.ps1
```

Open [the dashboard](http://localhost:5173/), choose Live, enter the printed target PID and connect. Select the alert to locate `/block`. Press Y in PowerShell within 60 seconds to freeze the separate hang app for 25 seconds, or N to skip. Check Snapshots for the dump. At the final prompt press a key to stop. Keep the terminal open during cleanup.

The watchdog prompt accepts Y or N and logs when it times out. For a hands-free run use the **-Automatic** switch. It includes the freeze and stops 15 seconds after recovery. [Two interactive rehearsals](evidence/final/rehearsals.txt) finished with no remaining demo processes or listeners. Both skipped the optional freeze. Closing the console early can leave services running.

### Manual startup

Use separate PowerShell windows from the root. Activate the environment in each Python window with `.\.venv\Scripts\Activate.ps1`. Run the backend as Administrator for Live. Use the PID of the Python process listening on 8000.

1. Start the target with `python simulator/target_app.py`.
2. Start the backend with `python -m tachyonpulse serve` on port 8100.
3. Open [the built dashboard](http://127.0.0.1:8100/) and choose Live.
4. Generate traffic with `python simulator/load.py --duration 300 --concurrency 10`. This mixed workload includes a deliberate memory leak. Stop the simulator after testing.

Press Ctrl+C in each manual window to stop its service.

## Investigate a capture

- **Single** shows a flamegraph and likely event-loop blockers. Width represents sample share. Self counts samples ending at a frame and inclusive counts samples passing through it.
- **Compare** shows changes in normalized shares. Check [the regression experiment](docs/week3-diff-notes.md) before interpreting a change as a slowdown.
- **Live** streams successive captures over a WebSocket, maintains a rolling view and flags sustained blockers. [Timing and reconnect results](docs/week3-live-notes.md) document delivery gaps.
- **Search** with / and clear with Esc. Highlight keeps context. Filter hides unrelated stacks. Use case sensitivity, a bounded regular expression or a minimum share. The URL retains the settings. Export report includes the selected data, independent of search. [Browser checks](evidence/day15-checks.md)
- **Snapshots** lets you search saved dumps. The [watchdog experiment](docs/week4-notes.md) explains the difference between a frozen loop and a stuck worker.
- **Async** groups samples by the innermost recorded task. See [async settings](docs/async-aware.md). Task state is unavailable in folded rows.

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

## Automated checks

[GitHub Actions](.github/workflows/ci.yml) requests Python 3.15 on Windows with prerelease fallback and a separate Node 22 dashboard job. Push and pull request checks run tests, lint and the production build. Privileged and real-process tests are excluded from hosted Python checks. [Both Windows jobs passed on 2e20b4c](https://github.com/Neev1809/Infotact-TachyonPulse/actions/runs/52981067842).

## Limits and safe use

The [December 28 audit](evidence/final/audit.md) measured 808.80 baseline and 836.73 profiled requests/s at 1 kHz. Apparent loss was −3.45%, with 5.27% variation between unprofiled controls. Neither a speedup nor overhead below 2% is established. Ten workers alternated /ok and /health on the same Windows laptop as the server. After a 10 s warm-up, six baseline/profiled pairs and four control pairs reversed order on alternating rounds, with 30 s per arm. Client CPU reached 99.2% of one logical processor. This limited workload cannot predict production overhead. The separate [historical Live experiment](docs/week3-live-notes.md) measured 2.76% loss.

- Windows only in testing, on one machine. External sampling can miss short calls. Percentages describe observations, not exact durations. **Overhead below 2% remains unverified.**
- Blocker detection is heuristic. The simulator sleep label uses local source. A hidden call can appear only as its caller. Health checks can miss stuck workers.
- A supervisor capture can miss request workers. All-thread counts include idle workers. Generator and JSON candidates can be harmless. The optional Waitress test saved its thread dump but CPython could not read an asyncio section. See [the exact failure](docs/realistic-targets.md). The executor experiment raised no loop candidate in that run.
- History keeps up to seven days within 500 MB. The [20-minute trial](docs/history-design.md) projected about 7.3 hours at that workload. History can drop windows under backpressure or disk failure. Live continues.
- Only the source checkout contains the simulator file used for source-assisted sleep labels.
- Keep the service on loopback. WebSockets check the browser Origin against the local dashboard allowlist. This provides no user authentication. Only profile processes you are authorized to inspect.
- Reports, URLs, screenshots and dumps can expose names, source lines and paths. Review before sharing. Raw snapshots stay local.

[MIT licence](LICENSE)

# TachyonPulse

**Local sampling profiler for async and multi-threaded Python services.**

TachyonPulse attaches to a running Python process by PID without restarting it or editing its code. It streams a flamegraph and flags possible event-loop blockers for investigation.

> Author: Neev Jain
> Status: In development

---

## Why TachyonPulse?

Debugging performance in live Python services is painful, especially in mixed `asyncio` + multi-threaded backends:

- Traditional profilers such as `cProfile` can slow an app down by 50% or more.
- They usually need code modifications or a service restart, which destroys the exact condition you are trying to observe.
- A single synchronous call (`time.sleep()`, a huge `json.loads()`) inside an `async def` can freeze the whole event loop, and it is hard to find.

TachyonPulse uses **statistical sampling** from a separate process. Sampling cost depends on the workload and capture settings.

## Example scenario

A senior SRE sees a sudden p99 latency spike in a live FastAPI + background-worker service. Instead of restarting it:

1. They point TachyonPulse at the running process ID.
2. TachyonPulse collects repeated short profiles.
3. They inspect the widest paths and the likely blockers in the live chart.
4. They can also compare two saved captures in a separate dashboard mode.

## Features

- **External PID attach**: sample a live process without pausing it or modifying its code.
- **Async-aware stack walking**: reconstructs asyncio task and `await` chains alongside OS thread stacks.
- **Event-loop blocker detector**: ranks possible synchronous work by sample share. A candidate is a clue, not a measured stall duration.
- **Differential flamegraphs**: compare two sets of samples (e.g. Commit A vs Commit B) to highlight functions that regressed in CPU time.
- **Live dashboard**: latest and rolling flamegraphs with likely blockers over a local WebSocket.
- **Process snapshots**: capture stacks on demand or automatically after repeated health failures.
- **Exportable reports**: self-contained HTML performance reports.

## Architecture

```
┌────────────────────┐    samples     ┌──────────────────────┐   WebSocket   ┌─────────────────────┐
│  Target Python     │ ─────────────► │  TachyonPulse Core   │ ────────────► │  Live Dashboard     │
│  process (by PID)  │  (external     │  - Sampler engine    │  (~2 s        │  React + D3         │
│  FastAPI + workers │   attach)      │  - Blocker detector  │   updates)    │  flamegraph         │
└────────────────────┘                │  - Diff compiler     │               └─────────────────────┘
                                      └──────────────────────┘
```

### Modules

| Module | Responsibility | Tech |
|---|---|---|
| **External Sampler Engine** | Attach to a live PID; sample OS thread stacks and asyncio task trees without pausing the target | Python 3.15 profiling / Tachyon sampling profiler |
| **Event-Loop Blocker Detector** | Identify coroutines holding the event loop above a threshold | `sys.monitoring` |
| **Differential Flamegraph Compiler** | Aggregate large volumes of raw samples into folded stacks; compute before/after regressions | Python (Rust optional, for speed) |
| **Live APM Dashboard** | Stream flamegraphs and thread dumps to the browser | React, d3-flame-graph, WebSockets |

## Requirements

- **Python 3.15** (the project relies on the new sampling profiler, PEP 799, and frame-pointer support, PEP 831)
- **Linux** recommended (external process attach typically needs ptrace-style permissions; use WSL or Docker on other platforms)
- Permission to attach to the target process (same user, or elevated privileges)
- Node.js 18+ for the dashboard
- *Optional:* Rust toolchain, if you build the fast differential compiler

> **Note:** Python 3.15 features and PEP numbers should be verified against the official Python documentation for the release you install, since APIs in new versions can change.

## Installation

```bash
# Clone the repository
git clone <your-repo-url> tachyonpulse
cd tachyonpulse

# Backend
python3.15 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Dashboard
cd dashboard
npm install
```

## Usage

```powershell
# Activate the Python 3.15 virtual environment, then start the target.
.\.venv\Scripts\Activate.ps1
python simulator\target_app.py

# In a second terminal, measure all seven routes.
.\.venv\Scripts\Activate.ps1
python simulator/load.py --duration 15

# Inspect the available commands and run the tests.
python -m tachyonpulse --help
python -m tachyonpulse attach --help
python -m tachyonpulse dump --help
python -m pytest tests/ -q
```

Use the PID printed by the target for profiling in Administrator PowerShell.
Attach prints pstats by default. With `--out`, it writes binary pstats unless
you select `--format collapsed` for text. Dump takes a single stack snapshot.
See [Week 1 verification](docs/week1-notes.md) for the current evidence and limitations.

### Inspect a saved profile

From the project root with the venv active, analyze the recorded folded
stacks and start the local API. The older samples.txt contains binary pstats.

```powershell
python -m tachyonpulse blockers --input evidence/stacks.txt
python -m tachyonpulse serve
```

In a second terminal in the dashboard directory with dependencies installed,
start Vite and open [the dashboard](http://localhost:5173/).

```powershell
npm run dev -- --host localhost --port 5173 --strictPort
```

Select a folded file from evidence, search for `block:40`, or select a
likely blocker to highlight its stack. The API on port 8100 reads saved
profiles independently of the simulator. See [Week 2 notes](docs/week2-notes.md).

### Watch a running process

Use the Python 3.15 environment with the current requirements installed. In Administrator PowerShell at the project root, start the loopback backend. This example makes the default settings explicit.

```powershell
.\.venv\Scripts\python.exe -m tachyonpulse serve --interval 2 --rolling-seconds 30
```

Set `--interval` to 1–10 seconds and `--rolling-seconds` between that interval and 120. Each attach takes additional time. Start Vite in a regular terminal as above. Open [Live](http://localhost:5173/), select **Live**, refresh the process list and choose the target PID or enter it manually. Click **Connect**. Compare the latest window with recent history. **Pause** freezes the display and **Resume** jumps to the latest sample. **Disconnect** releases your subscription.

The backend listens on 127.0.0.1:8100. Only the two local Vite origins on port 5173 are allowed by default. Keep the backend private and stop it after testing. See the [live notes](docs/week3-live-notes.md) for limits and measurements.

### Watch for hangs and inspect alerts

Start `python simulator/hang_app.py` from the project root in the activated environment. In Administrator PowerShell with the same environment, use the PID it prints. The example below used PID 17484. Replace that number for a new run.

```powershell
python -m tachyonpulse watch --pid 17484 --health-url http://127.0.0.1:8003/health --interval 2 --timeout 2 --failures 2 --out snapshots
```

Use the [demo routes](simulator/hang_app_README.md) to reproduce an incident. Ctrl+C stops monitoring. By default health checks are local, dumps have a 15-second timeout and the watchdog retains 20 incidents with a 60-second minimum gap. Treat snapshots as private. Start the API in Administrator PowerShell for live alerts.

```powershell
python -m tachyonpulse serve --alert-threshold 20 --alert-consecutive 2
```

Open the dashboard as above. **Snapshots** lists incidents from the project snapshots directory. Select one to inspect metadata and search the stack text. **Live** shows an alert when the same blocker path reaches 20% of samples in two consecutive windows. Three quiet windows clear it. Select an alert to find its frame. Applying a new threshold reconnects that viewer. See [Week 4 measurements](docs/week4-notes.md).

### Compare two saved profiles

Run these from the repository root using the Python 3.15 environment.

```powershell
.venv\Scripts\python.exe -m tachyonpulse diff evidence/demo-before.txt evidence/demo-after.txt
.venv\Scripts\python.exe -m tachyonpulse diff evidence/demo-before.txt evidence/demo-after.txt --out evidence/demo-diff.html
```

Open the HTML file directly for the offline report. For interactive comparison, start the API and dashboard as above, choose **Compare**, and select demo-before.txt and demo-after.txt. Click a row to search the flamegraph. Switch from Self to Inclusive to inspect callers. The defaults require 30 combined samples and a change exceeding 2 percentage points. See [the experiment and limits](docs/week3-diff-notes.md).

## Project structure

```
tachyonpulse/
├── tachyonpulse/          # Core package
│   ├── sampler/           # PID attach and stack sampling
│   ├── asyncwalk/         # asyncio task-tree reconstruction
│   ├── blocker/           # Event-loop blocker detection
│   ├── diff/              # Differential flamegraph engine
│   └── server/            # WebSocket streaming
├── dashboard/             # React + d3-flame-graph UI
├── simulator/             # Chaotic FastAPI target app
├── benchmarks/            # Overhead measurement scripts
├── tests/
└── README.md
```

## Development roadmap

| Week | Interpreter internals | Visualization and UI |
|---|---|---|
| **1** | PID attachment engine: CLI wrapper around the Python 3.15 profiling API to capture raw stack traces | Target workload simulator: chaotic FastAPI + asyncio app with memory leaks, CPU spikes and event-loop blockers |
| **2** | Async-aware walking: reconstruct coroutine chains alongside OS thread dumps | Flamegraph UI: React + d3-flame-graph rendering static folded stacks |
| **Mid review** | Overhead audit: benchmark the target with and without TachyonPulse | Detection check: pinpoint a hidden `time.sleep()` inside an `async def` route without modifying the target |
| **3** | Differential analysis: compare snapshots to find regressed functions | Live streaming: update the flamegraph over WebSockets every 2 s |
| **4** | Hung-process snapshots on health-check timeout | Dashboard polish: search filtering, "Event Loop Blocker" alerts, HTML export |
| **Final** | Demonstrate mastery of the profiling subsystem, frame pointers and non-intrusive diagnostics | Self-hosted lightweight alternative to Datadog / Pyroscope for modern Python |

## Performance goal

Throughput degradation of the target service with TachyonPulse attached must stay **under 2%**.

See the [official audit](docs/mid-review.md) for the A/A noise check and the [live experiment](docs/week3-live-notes.md) for the shorter WebSocket comparison.

## Testing

```bash
pytest tests/
```

Key acceptance test: TachyonPulse must correctly identify a blocking `time.sleep()` inside an async route without any change to the target's code.

## Learning resources

- Python docs: `asyncio`, `threading`, `sys.monitoring` (PEP 669), the 3.15 profiling documentation
- `py-spy` source and design notes (closest existing tool)
- Brendan Gregg's flamegraph material
- d3-flame-graph documentation

## License

MIT (update as appropriate)




.

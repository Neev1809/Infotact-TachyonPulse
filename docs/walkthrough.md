# TachyonPulse • eleven stops from request to report

Use the code at `v1.0-final-review`. Say the main paragraph, point to the example, then explain the limitation. Paths start at the repository root.

## 1. What travels through the system?

```text
FastAPI PID → CPython attach → folded rows → tree / blocker candidates / comparison
                                   ↓
                        saved files or Live windows → local API → React
Health probe → repeated failures → CPython dump → private snapshots
Saved rows or a displayed Live tree → report builder → offline HTML
```

I start with the question I want to answer. A capture shows where samples accumulate, while a dump shows what was on the stack at one instant. For a slow request I compare many observations. For an unresponsive service I want a dump before it recovers.

**Risk.** One snapshot can catch ordinary waiting. See `tachyonpulse/cli.py::main` and `tachyonpulse/watchdog.py::Watchdog.record`.

## 2. Make the problem reproducible

In `simulator/target_app.py`, `ok` and `health` are controls. The handlers `block` (/block), `slow_json` (/slow-json) and `cpu` (/cpu) occupy the loop with synchronous sleep, JSON parsing and arithmetic. `leak` (/leak) keeps a 10 KiB buffer per request and `thread_work` (/thread-work) polls a busy worker while yielding.

**Example.** /report in `simulator/mystery_app.py::report` hides a 50 ms sleep behind `simulator/mystery_helpers.py::fetch_page`. Under /work, `simulator/regression_demo/app_v1.py` and `app_v2.py::compute_score` change 80,000 iterations to 240,000.

**Risk.** In `simulator/hang_app.py`, /freeze (`freeze`) stops the loop for 25 s. /thread-stuck (`thread_stuck`) can leave /health responsive despite a worker waiting indefinitely.

## 3. Attach repeatedly or dump once

`tachyonpulse/cli.py::main` translates our options. In `tachyonpulse/sampler/attach.py`, `_check_target` checks the PID, destination and Windows elevation. `build_attach_command` builds the argument list for `run_attach`. `run_dump` captures text and handles its own output file.

**Example.** With illustrative PID 1234, the first line produces the second. Here python represents the active interpreter, actually `sys.executable`. The third line is the underlying all-thread dump.

```powershell
python -m tachyonpulse attach --pid 1234 --duration 15 --format collapsed --out stacks.txt
python -m profiling.sampling attach --duration 15 --output stacks.txt --collapsed 1234
python -m profiling.sampling dump --all-threads 1234
```

**Risk.** The PID can exit after validation. `_print_profiler_failure` translates recognized permission, missing PID and version errors. Keep the exit code. See [saved help](profiling-sampling-help.txt) and [CPython prerequisites](https://docs.python.org/3.15/library/profiling.sampling.html).

## 4. Turn text into widths

`tachyonpulse/flamegraph.py::parse_folded` splits off the positive count and separates caller names at semicolons. `folded_to_tree` adds that count at the root and along the path, merging children under the same parent.

**Example.** Two lines, `api;read 3` and `api 2`, give root 5 → api 5 → read 3. The api frame has 2 self samples and 5 inclusive samples.

**Risk.** `read_folded` rejects a malformed saved file. Live can skip bad rows, so check rejected counts before comparing widths.

## 5. Explain the sleep label

`tachyonpulse/blocker/detector.py::find_blockers` merges identical paths and computes share against all valid samples. It looks for a task marker or a loop ancestor. `_classify` recognizes sleep, simulator CPU work and JSON decoding. `_sleep_sites` inspects only the local simulator source.

**Example.** [Final analysis](../evidence/final/analysis.txt) shows 4,584 / 13,349 = 34.34% at block:40. The source supplies the sleep name.

**Risk.** A busy callback could be useful work. A hidden call may have no recognized leaf. Profile-only mode can flag an unconfirmed callback hotspot at 1% or more.

## 6. Compare shares

`tachyonpulse/diff/engine.py::_profile` removes numeric thread markers and counts leaf and inclusive observations. `diff_profiles` subtracts the before share from the after share. By default, it needs at least 30 combined observations and an absolute difference strictly above 2 percentage points.

**Example.** [Final comparison](../evidence/final/analysis.txt) gives compute_score 6,179 / 17,436 → 11,393 / 18,288, or 35.44% → 62.30% (+26.86 points).

**Risk.** The cutoff is a heuristic. Different traffic can change shares even with identical code. The older dashboard pair shows +28.13 points.

## 7. Follow one Live update

`tachyonpulse/server/app.py::live` checks Origin and query parameters before joining the PID session. In `tachyonpulse/server/live.py`, `Sessions.join` shares a sampler, `Profiler.__call__` captures a temporary folded file and `LiveSession.run` combines recent completed windows. On final disconnect `Sessions.leave` cancels and awaits the task, and the profiler cleans up its child.

**Example.** Two tabs on one PID share 2 s captures. A 30 s history holds at most 15 such windows and ages them out by time.

**Risk.** `LiveSession.publish` replaces stale queued updates for slow viewers. [Observed server gaps](../evidence/final/live.jsonl) averaged 2.203 s. Origin checks cannot authenticate local clients.

## 8. Raise and clear an alert

`tachyonpulse/server/alerts.py::Alerts.update` tracks the function and complete stack per viewer. By default a path must reach 20% in two consecutive windows. Three quiet windows move an active entry into history.

**Example.** For the same path, 21%, 23%, 5%, 0%, 0% raises on window 2 and clears on window 5.

**Risk.** Two different callers do not combine. Reconnecting starts fresh state. See `tachyonpulse/server/live.py::LiveSession.subscribe`.

## 9. Preserve evidence during a hang

`tachyonpulse/watchdog.py::Watchdog.check` defaults to two consecutive failures, 2 s polling and a 2 s timeout. A successful check re-arms it, with a 60 s minimum gap between ordinary incident captures. `Watchdog.record` requests all threads and then async tasks. `save` defaults through the watchdog to 20 retained incidents.

**Example.** [One freeze](../evidence/final/watchdog.txt) produced 11 timeouts and one saved incident. The dump shows line 37 in freeze.

**Risk.** The second view can come after recovery. A healthy route can miss a stuck worker.

## 10. Export a report

`tachyonpulse/report.py::build_report` assembles metadata, self and inclusive rankings, candidates, a zoomable graph, limits and optional comparison or snapshot sections. `safe` HTML-escapes text and the serialized tree inside a data attribute. The inline renderer reads that attribute with JSON.parse.

**Example.** A frame called `<script>` displays as a label. [Report tests](../tests/test_report.py) cover hostile strings and offline output.

**Risk.** Escaping protects the page from markup injection. Source lines and paths remain readable, so review them before sharing.

## 11. Show the dashboard

`dashboard/src/App.jsx::App` requests saved data from `tachyonpulse/server/app.py::flamegraph` and `blockers`. In `dashboard/src/components/`, `Compare.jsx::Compare` uses the diff endpoint and `Live.jsx::Live` receives WebSocket snapshots. `SearchGraph.jsx::SearchGraph` applies `dashboard/src/lib/filterTree.js::filterTree`, then `FlameGraph.jsx::FlameGraph` updates D3.

**Example.** Select chaotic-samples.txt, search block:40, filter and clear. `ExportReport.jsx::download` sends report data to `tachyonpulse/server/app.py::report`.

**Risk.** Filtering the view does not redact the export. The picker lists top-level evidence files only (`server/app.py::files`). Use the CLI for nested final captures.

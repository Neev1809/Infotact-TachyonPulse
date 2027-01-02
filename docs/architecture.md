# TachyonPulse deployment and data flow

## Single local server

The console entry point in pyproject.toml invokes tachyonpulse.cli.main. Build Vite first. setup.py copies dashboard/dist into tachyonpulse/static during wheel construction. In an editable checkout the server falls back to the source build directory. The API reads evidence/ and snapshots/ relative to the directory where the server was started.

```text
Browser at 127.0.0.1:8100
  /           → Vite files or SPA index
  /api/*      → saved profiles, diff, reports, snapshots, processes, history
  /ws/live    → Sessions → one LiveSession per PID → CPython attach subprocess
                            ├─ per-viewer queue and Alerts
                            ├─ rolling view of completed windows
                            └─ optional bounded Writer → local SQLite
Separate watch command → health check → CPython dump → private snapshot folder
```

Production uses a single web server. A profiler subprocess still runs during a capture. React uses relative API paths and derives the WebSocket URL from the page. Vite proxies /api and /ws to port 8100 in development. The demo supervisor opts into the localhost:5173 development origin. An independent Vite session needs that origin explicitly in TACHYON_ORIGINS on the backend. Default WebSocket origins are localhost and 127.0.0.1 with the configured server port.

## Data boundaries

The 0.9 dashboard uses the same folded tree for the top-down graph and task table. Each terminal weight contributes once to its innermost task marker. The denominator includes unmarked samples. Live uses the same grouping when async capture is enabled. [Time estimates](async-aware.md) have a separate ordered Gecko reader and do not use folded counts or the percentage alert threshold. Aggregation and differential counting run in Python.

Static requests cannot fall back from unknown API or WebSocket paths into HTML. Evidence and snapshot routes check names, directory boundaries and file size. POST bodies have a streamed 4,500,000-byte limit. Local-only access and Origin checks do not authenticate a local process. Avoid exposing the server through a public proxy. Exported HTML may contain sensitive source details.

History is disabled unless requested. Its database path defaults to data/history.sqlite3, configurable via TACHYON_HISTORY_DB. GET /api/history/sessions lists the newest 500 sessions. GET /api/history/profile accepts session, from and to. GET /api/history/compare adds other_session, other_from and other_to. Use ISO timestamps with an explicit timezone. Windows are selected by start time, including the lower bound and excluding the upper. The API rejects ranges longer than one day and large aggregates. See [storage rules](history-design.md).

## Verification

A fresh non-editable installation was launched outside the checkout on 127.0.0.1:8210. A headless Chrome session loaded the installed index, JavaScript and CSS, selected a synthetic 120-sample profile and compared it with a second 120-sample session. The result showed opposite 100-point changes for disjoint leaves. This verifies the installed data flow independently of sampling accuracy.

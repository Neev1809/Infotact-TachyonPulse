# TachyonPulse 0.9.0

A local Windows dashboard for exploring Python call stacks, comparing saved profiles and diagnosing event-loop stalls. Tested with Windows and CPython 3.15.3. Use the same Python minor version on the target. Administrator rights are required for Live attachment. A built wheel includes the dashboard. Building from source additionally needs Node.js and npm.

## Five steps for the wheel

1. Open PowerShell in a working folder with the wheel. Create a CPython 3.15 virtual environment.
2. Activate the environment. Install the local tachyonpulse-0.9.0-py3-none-any.whl with pip.
3. Check `tachyonpulse --version`. Expect 0.9.0 and Python core.
4. Put trusted folded text profiles in evidence/ under the working folder. Start `tachyonpulse serve --port 8231`.
5. Open [the local page](http://127.0.0.1:8231/). Select a capture or pick Async and open async-tasks.txt if copied. Stop with Ctrl+C.

The [example](../evidence/async-tasks.txt) is distributed separately. History is opt-in and defaults to data/history.sqlite3 under the working folder. Snapshots can contain sensitive information. Uninstalling the package leaves user data in place.

See [verification](final-regression.md), [detector quality](detector-quality.md) and [measured performance](performance.md). Pending checks include elevated regression, the hour-long soak and the final latency comparison. Only Python is available for aggregation. The original labelled set and Rust toolchain were unavailable. No 1.0 claim or tag.

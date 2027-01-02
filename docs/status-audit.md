# 0.9.0 status audit

The [2 January regression record](final-regression.md) supersedes historical results below for this build. The initial 127 tests, Vite build and fresh editable installation passed. No carry-over failure blocked the core dashboard. The performance file and synthetic generator were missing and have been [recreated](performance.md).

| Area | Current result | Evidence |
| --- | --- | --- |
| Install, dashboard, comparison and offline reports | Works | [Wheel, browser checks and tests](final-regression.md) |
| Async and timing | Partial | [Real callback captures](detector-quality.md), no elevated web workload rerun |
| Live, history, watchdog and worker selection | Partial | [Non-admin checks](final-regression.md), elevated checks pending |
| Detection, earlier labels | Partial | [Five fixtures and two sites](detector-quality.md), Day 18 corpus missing |
| Performance, portability and Rust | Unverified beyond Python on Windows | [Python baseline](performance.md), Rust tooling missing, latency and soak pending |
| CI and security | Local checks passed | [Regression](final-regression.md). Tracked text scan for common token patterns, private keys, personal paths, unfinished-work markers, debug output and example domains found no exposed credentials. Example domains occur in negative validation tests. The dependency review below dates to Day 20. |

## Day 20 record

The checkout at 96c4777 contained no earlier status audit or brief-compliance file. This reconstruction uses local checks and the [earlier review](final-review.md). The starting tree was clean. The 110-test baseline and Vite build passed. A fresh editable install failed with “neither 'setup.py' nor 'pyproject.toml' found.” No other broken core path was established by the baseline.

| Area | Status | Scope of evidence |
| --- | --- | --- |
| CLI installation | Works | Added packaging and console entry point. Clean editable and non-editable environments passed pip check. |
| Single server | Works | [Installed browser check](architecture.md), deployment and Origin tests. Production dashboard and API on port 8210. |
| Attach and Live | Works | Five [local workloads](realistic-targets.md) returned all-thread captures and Live data under Administrator. |
| Detection | Partial | Original rules missed JSON encoding and two generator paths. Fixed rules replayed on identical profiles. False positives and hidden operations remain possible. |
| Diff | Works | Existing comparison tests, range parity test and installed Chrome comparison of synthetic sessions. |
| Snapshot | Partial | All five manual thread views worked. Waitress exposed no asyncio section. No new automatic outage occurred. [Earlier freeze](../evidence/final/watchdog.txt) tested automatic capture. |
| Report | Works | Each workload report opened with networking disabled. Escaping and offline tests retained. |
| History | Works locally | [Store](history-design.md), tests for failure, retention, size, invalid queries, SQL injection and range comparisons. Recording requires opt-in. |
| CI | Works | [Windows run on 2e20b4c](https://github.com/Neev1809/Infotact-TachyonPulse/actions/runs/52981067842) passed Python and dashboard jobs. Administrator-only experiments remain separate. |
| Earlier labelled detector set | Missing | Day 18 study pages were present but no labelled corpus. Kept the existing detector tests and added [new samples](../tests/data/day20). |
| Portability | Unverified | Windows and CPython 3.15.3 only. |
| Throughput cost below 2% | Unverified | [Control noise](../evidence/final/audit.md) exceeded the target. Storage measurements do not replace that experiment. |

The frozen tag v1.0-final-review remains at c957ce7. Subsequent Day 20 changes are on main.

## Security and dependency review

The pinned core requirements, optional workload dependencies and installed project environment were checked with pip-audit. npm audit reported zero known vulnerabilities, including development packages. These are point-in-time findings, not guarantees. No major-version remediation was applied.

The server now limits POST bodies before JSON decoding, bounds profile size and depth, checks local hosts, keeps directory checks and suppresses path-bearing Live errors. Snapshot contents remain intentionally sensitive. Host and Origin rules are defense in depth, not credentials. A local process with access can still read data. The size cap applies to the history database, not reports, dumps or temporary journal files. See [architecture](architecture.md) for limits and data locations.

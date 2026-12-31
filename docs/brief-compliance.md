# Day 20 acceptance record

This document was absent at carry-over. [Status audit](status-audit.md) distinguishes the starting state, current checks and remaining limits.

| Requirement | Implementation and checks |
| --- | --- |
| One-process web deployment | [Build and serving](architecture.md), [static and Origin checks](../tests/test_deployment.py). The wheel includes the current Vite build. Build before installing. |
| Realistic targets | [Results](realistic-targets.md) cover SQLite-backed FastAPI, aiohttp, Waitress, Uvicorn workers and executor offload. These are purpose-built integration workloads. External production services remain untested. |
| Worker selection | [find](../tachyonpulse/find.py) lists local listener owners and descendants. The responding PID distinguishes workers from supervisors. |
| History | [Design](history-design.md), [store and API tests](../tests/test_history.py) and [History tab](../dashboard/src/components/History.jsx). Two independent UTC ranges use the existing diff engine. |
| Automation | [Workflow](../.github/workflows/ci.yml) runs Python and Node checks independently on Windows. [setup-python documentation](https://github.com/actions/setup-python/blob/main/docs/advanced-usage.md#allow-pre-releases) describes prerelease fallback. The job requests 3.15, prints the resolved version and fails if setup cannot provide it. There is no unreported downgrade. |
| Security | [Server limits](../tests/test_limits.py), [API tests](../tests/test_server.py), [report escaping](../tests/test_report.py) and the dependency review in the audit. |

CI excludes admin and real-process markers. Optional integration tests skip when the corresponding dependencies are unavailable. The [first hosted Windows run](https://github.com/Neev1809/Infotact-TachyonPulse/actions/runs/52981067842) passed both jobs at 2e20b4c. The badge was added after verifying that conclusion. The local test interpreter was CPython 3.15.3. The hosted status confirms setup succeeded but does not establish the exact patch version.

# Windows regression • 2 January 2027

Local Git clone without shared objects, fresh CPython 3.15.3 environment, editable dev install plus optional workload dependencies and npm ci. The first collection started before pip finished and failed with eight import errors. After installation completed, 133 tests passed at fc0141a. Fast-forwarding the clone to af134d7 added the recorded task fixture and one test. Final results follow. A blocked item fails the release gate even if an earlier run worked.

| Check | Result | Evidence and limits |
| --- | --- | --- |
| Non-admin suite | Pass | 134 Python tests in 10.76 s, one Starlette client deprecation warning. Six Vitest tests in two files, Vite build, Ruff and Oxlint passed. |
| Single server | Pass | Actual console command on loopback port 8231. Headless Chrome loaded the API and dashboard from the same origin. |
| Chaotic target, attach, dump and task data | Blocked | Replayed the saved chart. The [task example](../evidence/async-tasks.txt) ran locally via CPython run. Elevated HTTP capture and dump still required. |
| Mystery | Partial | Saved capture localized fetch_page:13 at 13,550 samples (92.44%). [Ordered callback run](detector-quality.md) flagged it at 20 ms and excluded it at 100 ms. The hidden sleep cannot be named from this evidence alone. |
| Regression | Pass on recorded pair | compute_score moved from 35.08% to 63.21% (+28.13 points). Chrome found it under Compare. The CLI exported the comparison. No fresh process capture. |
| Five-minute Live, alerts and history | Blocked | Administrator run unavailable. Day 20 history results are separate. |
| Watchdog positive and negative cases | Blocked | No new freeze or worker-stall trial. |
| Five realistic targets | Blocked | [Replay results](detector-quality.md) only. No new attachments. |
| Offline reports | Pass | Generated single, comparison and snapshot reports of 26,188 / 87,788 / 36,232 bytes. Opened all three in offline Chrome. A normal dump was correctly rejected as folded input. Used chaotic samples and attached the separate hung-sample dump. |
| Cleanup | Partial | Test server children remaining 0. No listeners on 8000, 8001, 8003, 8201–8205, 8211 or 8231 at inspection. Private clone and evidence preserved under ignored snapshots. Elevated cleanup untested. |

## Packaging and interface

Built the wheel from the source archive using python -m build. The wheel's 30 members included one index, one JS and one CSS asset. Zip inspection found no evidence, snapshots, environment files, local databases or personal home paths. The isolated install reported TachyonPulse 0.9.0 (Python core) and pip check passed. After rebuilding with the sample shortcut, repeated installed version, Chrome and uninstall checks. The working directory was outside the source package. Only the test environment was uninstalled.

At 1370 and 390 CSS pixels Chrome visited all six modes with no document overflow. Exercised search, Filter, Clear, blocker selection, comparison results, invalid PID feedback and selection of demo-report from the recorded example. History and Snapshots navigation checks do not certify fresh acquisition.

## Open operator tests

The [operator harness](../scripts/day22.py) is prepared for a five-minute alert and history check, 60-minute soak with a watchdog, and warm-up plus alternating throughput pairs. No minutes or overhead rounds were collected in this review because the Administrator step is outstanding. Do not infer memory stability or a maximum latency from the shorter Day 20 experiment.

The harness records all update gaps, including initial connection delay, and the maximum gap per minute. Summary values are minimum, arithmetic mean and maximum across minutes. RSS, TCP sockets, children and database bytes are point samples. CPU is measured over each interval. The five-minute load is scheduled to finish early to observe alert clearing. The hour-long load stays active.

# Verification log · 24 December 2026

## Fresh environment

On Windows 11, cloned the local Git repository at 524a9ce with git clone --no-local into a new temporary directory. The restricted shell initially could not locate Python through the launcher. Running the installed launcher in the user's normal environment found CPython 3.15.3. No edits to the clone were needed.

Followed the [install block](../README.md#install-on-windows) with a new virtual environment, without pip's package cache. Dependency check passed. Pytest passed 107 tests without Administrator access. Starlette warned about its deprecated httpx TestClient integration. Node 22.23.4 and npm 10.9.9 installed 85 packages with zero reported vulnerabilities. Vite built successfully, Vitest passed four tests and lint passed. The checkout stayed clean. This check preceded the demo wrapper and final documentation. [Demo log](demo-check.txt)

## Dashboard at localhost port 5173

Each Export report request returned HTTP 200 from POST /api/report. Observed download sizes were 25.5 KiB in Single, 82.7 KiB in Compare and 17.2 KiB in Live.

- Single retained the block:40 filter across reload. One matching stack accounted for 39.25% of the samples.
- Compare matched five stacks for compute_score (63.22% including callers' matching paths). An unmatched opening bracket in regex mode produced an inline error. The table reports a separate self share.
- Live showed PID 29664. Search persisted across updates from window 2 through 11.

## Standalone HTML

Used the CLI report command with these options. Sizes refer to the generated files before Git line-ending conversion.

| Output | Input and options | Bytes | Browser observation |
| --- | --- | ---: | --- |
| [Chaotic](report-chaotic.html) | chaotic-samples.txt, PID 21544, 15 seconds | 26,188 | 13,638 samples across 92 stacks. Clicking block:40 zoomed to 5,353. Reset restored the graph. Narrow labels clip until zoom or hover. |
| [Comparison](report-diff.html) | demo-before.txt with --compare evidence/demo-after.txt, 20 seconds | 84,689 | The comparison table marks compute_score as a regression from 35.08% to 63.21%. |
| [Hang](report-hung.html) | same chaotic capture with --snapshot evidence/hung-sample.txt | 36,232 | Below the tables, a separate attachment shows the dump including time.sleep(25). It belongs to PID 17484, a different process and incident. |

Opened all three through a temporary loopback viewer with network subresources blocked by Content Security Policy. The host network adapter stayed on. This checks rendering without external assets, with [automated checks](../tests/test_report.py) for remote references, hostile frame names, optional comparison and empty input. [Full-page screenshot](report-screenshot.png)

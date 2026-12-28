# Final verification • 28 December 2026

## Administrator measurements

- [Terminal excerpt](administrator.txt) covers the Day 10 runner through regression startup, with local temporary paths removed. [Audit](audit.md) includes all smoke and official measurements and links to both JSON files.
- [Chaotic](chaotic-samples.txt) and [mystery](mystery-samples.txt) came from 15 s collapsed attaches under 60 s traffic in `python scripts/day10.py all`.
- [Before](demo-before.txt) and [after](demo-after.txt) came from `python simulator/regression_demo/capture.py` with matched /work, /render and /ok traffic. [Detector and comparison output](analysis.txt) includes the exact replay commands.
- [Live events](live.jsonl) came from a WebSocket subscription to /ws/live?pid=18484 on the default local server. Ten workers requested /ok and /block for 35 seconds and then stopped. Each row records server time, samples, skipped rows, load status and alerts. Subtract adjacent UTC timestamps for delivery gaps.

## Local checks

- [Interactive rehearsals](rehearsals.txt) ran demo.ps1 twice in fresh shells. Both skipped the freeze. The prompt now ignores unrelated keys and distinguishes a timeout from N.
- [Automatic run](watchdog.txt) used demo.ps1 -Automatic. A reviewed excerpt preserves the blocking line. Full private snapshots stay outside Git.
- [Fresh install](clean-install.txt) records the checks on the final code revision, including three additional prompt tests. The subsequent submission changes are documentation and evidence only.

[Local checks](local-checks.txt) records output on Windows at f3fb2a2. Each section names the command or browser check. The checkout path is replaced with `<repo>`. The CLI replay uses the original saved files. The four browser pages reported offline and no page errors or external requests. These checks cover rendering, not every control.

The tracker branch main and origin/main both pointed at f3fb2a2. No final tag existed. The largest tracked file was report-screenshot.png (987,760 bytes). No reachable Git blob exceeded 5 MB. Loose and packed Git objects occupied 2.32 MiB and 374.25 KiB respectively. A tracked-text scan found no matching home paths, common credential assignments, bearer credentials, private keys or recognized GitHub/AWS key prefixes. This does not rule out secrets in images or history. Reviewed samples expose source lines, module names and PIDs.

The sole document marker was in docs/concepts.md line 21. The compiler flags of every native library on this machine remain unknown. No TODO, TBD or repository URL placeholder was found in the scanned Markdown, HTML and text files.

# TachyonPulse • review cheat sheet

TachyonPulse samples a running Python service, shows where requests may stall, compares two recordings and saves a stack snapshot when health checks fail.

## Five results to remember

| Topic | Say this | Evidence |
| --- | --- | --- |
| Overhead | −3.45% signed loss, but 5.27% control variation. We cannot establish cost below 2% or a speedup. | [audit.md](../evidence/final/audit.md) |
| Live | 2.203 s average gap across 28 server intervals. Browser rendering time was outside this measurement. | [live.jsonl](../evidence/final/live.jsonl) |
| Regression | compute_score rose 35.44% → 62.30%, **+26.86 percentage points** in the final pair. The older dashboard pair shows +28.13 points. | [analysis.txt](../evidence/final/analysis.txt) · [dashboard pair](../docs/week3-diff-notes.md) |
| Blocker | 4,584 of 13,349 samples (34.34%) ended at block:40. Source inspection supplied the sleep label. | [analysis.txt](../evidence/final/analysis.txt) · [capture](../evidence/final/chaotic-samples.txt) |
| Tests | 110 Python tests and 4 dashboard tests passed in the clean installation. | [clean-install.txt](../evidence/final/clean-install.txt) |

## Four commands in order

Use Administrator PowerShell in the repo root for the first two lines. Open [Live](http://localhost:5173/) on the printed **target listening PID**, choose Y promptly for the watchdog, check Snapshots, then press a key at the stop prompt. Show the saved files with the last two lines.

```powershell
.\.venv\Scripts\Activate.ps1
.\scripts\demo.ps1
python -m tachyonpulse blockers --input evidence/final/chaotic-samples.txt --threshold-pct 30
python -m tachyonpulse diff evidence/final/demo-before.txt evidence/final/demo-after.txt
```

## Three limits to volunteer

- A sample share cannot tell us the duration of one request.
- A hidden sleep can appear only as its Python caller. [Mystery case](../evidence/final/analysis.txt)
- The [audit](../evidence/final/audit.md) used one laptop and only /ok and /health. The load generator competed with the server.

**Fallback.** Switch after two failed attempts or two minutes, whichever comes first. Switch immediately if elevation is unavailable. Say “This part is shown from a recorded run.” Open the [offline pack](fallback.md) and follow the [review plan](review-day-plan.md).

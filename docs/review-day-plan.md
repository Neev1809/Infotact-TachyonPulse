# Review day • a 15-minute run of show

Suggested timing for a 10-minute demonstration and 5 minutes of questions. Keep [the fallback](fallback.md) available throughout. If the slot is shorter, skip the search tour before cutting the evidence discussion.

## Prepare before sharing

| Time | Action |
| --- | --- |
| T−30 min | Plug in, close background workloads, check network and security notifications, keep protection enabled. Follow [preflight](preflight.md) for versions, tracker, six ports and tests. |
| T−20 min | In Administrator PowerShell from the root run `.\scripts\demo.ps1 -Automatic`. Connect Live to the printed target PID. Confirm the freeze, saved snapshot, recovery, empty remaining PID list and free ports. [Expected log](../evidence/final/watchdog.txt) |
| T−10 min | Open a fresh Administrator terminal for the demo, an ordinary terminal with the venv active for saved-file commands, the [dashboard URL](http://localhost:5173/) as a bookmark, [final review](final-review.md), [evidence folder](../evidence/README.md) and [walkthrough](walkthrough.md). The URL needs the running demo. |
| T−5 min | Extract the [fallback pack](../evidence/fallback/recorded-review.zip). Open all three reports locally in a second window, check zoom and text size, hide private logs and notifications. |
| T−1 min | Check which screen is shared. Keep the target PID visible and leave the supervisor terminal open. |

## Demo order and words to use

| Time | Show | Say |
| --- | --- | --- |
| 0–1 | Run `.\scripts\demo.ps1` from the root. Open the dashboard and enter the target listening PID in Live. | “I can sample the running service without adding profiler calls to the routes.” |
| 1–2 | Once the watchdog prompt appears, press Y within 60 seconds, even if you are still setting up Live. Watch the second service freeze. | “A separate health probe captures evidence while this other service is unresponsive.” |
| 2–3 | Select the Live alert, search block:40 and show the source. Clear the filter. | “The Python frame identifies the caller and the source line tells me it sleeps.” |
| 3–4 | In Snapshots look for the current hang PID and freeze:37. Verify recovery in the terminal. | “The watchdog saved one incident for this outage and re-armed after recovery.” |
| 4–5 | Compare top-level demo-before.txt and demo-after.txt. Point to compute_score. | “This recorded pair gained 28.13 percentage points of self samples, which is a lead for investigation.” |
| 5–6 | Export the comparison and open the downloaded report locally. At the stop prompt press a key before the five-minute auto-stop and check remaining PIDs. | “The self-contained report remains usable when the servers stop.” |
| 6–8 | In ordinary PowerShell run the final diff below and open [all benchmark rounds](../evidence/final/audit.md). | “The fresh pair gained 26.86 points, and 5.27% control variation prevents me from claiming overhead below 2%.” |
| 8–10 | Contrast the [mystery case](../evidence/final/analysis.txt) with the source. Leave two minutes of flexibility for slow startup or questions. | “I can locate fetch_page at 95.20%, but its stack alone cannot name the hidden sleep.” |
| 10–15 | Take questions with the [question bank](viva-questions.md) available for later study. | “I can show the file or measurement behind that claim.” |

Only describe an event as live if it actually occurs. The dashboard pair comes from [the earlier experiment](week3-diff-notes.md). The nested final pair is available through the CLI, outside the top-level dashboard picker (`tachyonpulse/server/app.py::files`).

```powershell
python -m tachyonpulse diff evidence/final/demo-before.txt evidence/final/demo-after.txt
python -m tachyonpulse blockers --input evidence/final/mystery-samples.txt --profile-only
```

## If the demonstration breaks

Switch after **two failed attach attempts or two minutes of troubleshooting**, whichever comes first. Switch immediately if elevation is unavailable or the machine blocks attachment. Check the printed PID, matching Python version and terminal once. Keep security settings intact.

Say “The live capture failed here. This part is shown from a recorded run. I’ll show which observation supports the claim and where it falls short.” Show report-chaotic.html, live-alert.png, report-hung.html and report-diff.html in that order. The hang dump and profile are separate observations. If the watchdog prompt timed out, identify the saved example explicitly. Use the stop prompt and recheck ports before leaving. See `scripts/demo.py::run` and [recorded cleanup](../evidence/final/rehearsals.txt).

## Readiness at the Day 17 check

- [x] Started clean on main at c957ce7, matching v1.0-final-review and origin/main. The study guides follow the frozen release.
- [x] Project Python 3.15.3, Node 22.23.4 and npm 10.9.9 available. Python tests passed (110, one Starlette deprecation warning) and dashboard production build passed.
- [x] No listening sockets observed on 8000, 8001, 8002, 8003, 8100 or 5173 at check time. Recheck on the presentation machine.
- [x] Git fetch succeeded. The 14-entry fallback ZIP passed its integrity check. The [Day 16 automatic rehearsal](../evidence/final/watchdog.txt) succeeded.
- [ ] Plug in the laptop (on battery at check time), close competing apps, check security notifications and verify venue connectivity.
- [ ] Open Administrator PowerShell, repeat the automatic rehearsal on the day, check cleanup and arrange the fallback window.
- [ ] Confirm tracker credit, submission deadline and format, and approve the existing MIT licence. A successful push cannot confirm tracker credit.
- [ ] Rewrite [concept notes](concepts.md) in your own words and practise aloud twice. Native library build flags remain (unverified) at line 21. Keep that qualification unless build evidence is available. A backup screen recording is optional.
- [ ] Practise the mock viva when ready. Only record a score and weak topics after actual answers. Keep the practice log private unless sharing is approved.

# Week 2 progress

## 18 December 2026

- Confirmed Python 3.15.3 supports task-based sampling. The CLI now rejects
  combining async mode with all threads. See [comparison notes](week2-async-notes.md).
- Built a Vite and React demo with d3-flame-graph 5.0.0 using Node 22.23.4.
  Run `npm ci` and `npm run dev` inside dashboard and open Vite's local URL.
  In the browser the example showed 12,000 samples. Zooming into slow_json
  showed 3,300 samples, and Reset zoom restored the full graph. The handler
  selector replaces the example tree. The chart uses static data only.
- Implemented folded_to_tree with inclusive counts. Blank frames, missing
  counts and nonpositive or noninteger counts are skipped. The 199 rows in
  evidence/stacks.txt summed to 15,092 across 51 thread roots, matching the
  converted tree. This is a sum of folded weights across threads, distinct
  from the profiler's reported 15,000 sampling intervals.
- All 24 Python tests passed with one Starlette deprecation warning. The
  dashboard production build and lint checks passed.

## Days 8 and 9

The dashboard now reads saved profiles through the FastAPI service on
port 8100. The file list filters invalid text and binary pstats. Both data
endpoints reject paths outside evidence. In the browser, stacks.txt showed
15,092 folded samples. Searching for block:40 matched one frame. Selecting
time.sleep highlighted 30 frames and displayed the path from leaf to root.

The blockers command reported the following leading result from stacks.txt.

```text
 Samples    Share  Likely blocker               Basis            Attribution
    5110   33.86%  time.sleep                   source line      loop heuristic
```

This is a source-assisted inference from the unmodified simulator. The
capture has no explicit time.sleep frame. See [the detector rules](week2-async-notes.md).
The dashboard build and lint checks passed. All 44 Python tests passed,
including path rejection, detection and benchmark logic tests.

### Benchmark and review status

The draft warms up for 10 seconds and alternates measurement order across
five pairs of 30-second windows. Ten workers use only /ok and /health.
The profiler requests two extra seconds with a one-second startup allowance.
The script checks that the attach process stays alive and writes a profile.
This approximates overlap and does not synchronize individual sampling ticks.
It saves per-round RPS, means, sample standard deviations and percentage
degradation relative to baseline in evidence/overhead-results.json.

Day 10 superseded the draft with a smoke check, six A/B pairs and four
A/A pairs. Control variation reached 3.50%, leaving the overhead goal
unresolved. Blind reports located both sleep call sites but could not
name the native function. See the [mid-project review](mid-review.md)
for measurements, the mystery flamegraph and reproduction steps.

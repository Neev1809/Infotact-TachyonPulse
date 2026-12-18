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

Next, compare the Administrator captures for /block, investigate await chains
alongside thread stacks, then connect real profile data to the dashboard.

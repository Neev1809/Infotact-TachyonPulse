# TachyonPulse mid-project review

Neev Jain · Roll No. 2505047

## What TachyonPulse does so far

TachyonPulse uses Python 3.15 to sample a running process from outside. It can capture a snapshot or a timed profile, turn folded stacks into an interactive flamegraph and flag possible event-loop blockers. The dashboard reads saved evidence through a local FastAPI service. The simulator stays unchanged while the profiler runs.

## Overhead audit

**Result.** The [official audit](../evidence/overhead-results.json) cannot establish overhead below 2%. The two unprofiled controls differed by 3.50%, exceeding the 2% threshold on their own. All six A/B and four A/A pairs are included. No rounds were discarded.

| Arm | Mean requests/s | Sample standard deviation (requests/s) |
| --- | ---: | ---: |
| Baseline | 597.32 | 25.18 |
| Profiled at 1 kHz | 628.47 | 48.79 |
| Control 1 | 617.10 | 55.46 |
| Control 2 | 595.51 | 55.46 |

Signed degradation was **−5.21%**. Throughput was higher while profiling, but this experiment cannot establish a speedup. Client CPU ranged from 98.9% to 99.7% of one logical processor, so the load generator may have limited throughput. The signed degradation did not reach +2%, so the runner skipped 250 Hz. The separate [smoke check](../evidence/overhead-smoke.json) recorded −6.40% degradation and 3.04% control noise. Both files retain full precision.

**Machine.** Intel Core i7-13620H, 10 physical cores and 16 logical processors, 24 GiB installed RAM, Windows 11 Home Single Language build 26300, Python 3.15.3. The operator confirmed mains power, Best performance mode, closed browsers and heavy apps, and paused IDE indexing. The preflight check independently showed AC power and the Balanced power plan. The plan name alone does not verify the selected performance mode.

**Protocol.** The runner first checks two A/B and two A/A pairs at 10 seconds per window. Smoke results go to `evidence/overhead-smoke.json` and are excluded from the official summary. Each run warms up for 10 seconds. Ten client workers alternate only /ok and /health. Each official run has six baseline/profiled pairs followed by four baseline/baseline pairs. Both groups reverse order every other pair. Every observation window lasts 30 seconds. The profiler requests 32 seconds with one second allowed for startup. Process checks and a nonempty output file verify execution, but cannot guarantee exact sampling boundaries.

The default run uses the profiler's 1 kHz setting and writes `evidence/overhead-results.json`. If its measured degradation reaches 2%, the runner repeats the entire method with `--sampling-rate 250hz` and retains both files, using `evidence/overhead-250hz.json` for the second run. A lower rate may miss brief calls. Partial JSON without a completed interpretation is not a finished audit.

**Decision rule.** Each arm has a mean RPS and sample standard deviation. Degradation is 100 times the difference between baseline and profiled means divided by the baseline mean. A/A noise is the absolute value of the same calculation for the two control arms. Noise of 2% or more prevents an under-2% conclusion. A smaller change within noise is indistinguishable from run variation. Negative degradation means higher observed profiled throughput.

**Limits.** The server, profiler and client compete for CPU on one laptop. Each window records client process CPU as a percentage of one logical CPU. Near 100% suggests the client may be limiting throughput. The two lightweight routes and small number of pairs limit generalization. The A/A comparison is a practical noise check, not a confidence interval.

## Detection check

The acceptance test requires the profiler-only report to identify time.sleep under the relevant route. A frequently sampled Python caller alone does not prove the identity of a native callee. The review uses `--format collapsed` explicitly because the default file format is binary pstats. The detector receives the full path and has no access to the mystery helpers during blind classification.

| Case | Evidence and result |
| --- | --- |
| [Original /block](../evidence/chaotic-samples.txt) | PID 21544. The leading leaf was target_app.py:block:40 with 5,353 of 13,638 folded samples (39.25%). Source inspection confirmed time.sleep(0.05) on line 40. |
| [Mystery /report](../evidence/mystery-samples.txt) | PID 9900. The leading leaf was mystery_helpers.py:fetch_page:13 with 13,550 of 14,658 folded samples (92.44%). Source inspection confirmed time.sleep(0.05) on line 13. |

Each unmodified app ran under 60 seconds of mixed traffic from ten workers. The original received 2,288 requests including 420 to /block. The mystery app received 4,412 including 1,092 to /report. All returned HTTP 200. Each 15-second attach reported 15,000 samples. The profiler printed error rates of 9.08 and 2.28 respectively. The percentages below use each saved file's folded total.

Leading rows from the two blind reports, followed by their stack endings

```text
    5353   39.25%  target_app.py:block:40       hot leaf only    loop heuristic
   13550   92.44%  mystery_helpers.py:fetch_page:13 hot leaf only    loop heuristic

routing.py:run_endpoint_function:388 -> target_app.py:block:40
routing.py:run_endpoint_function:388 -> mystery_app.py:report:45
  -> mystery_app.py:assemble_summary:40 -> mystery_helpers.py:collect_items:5
  -> mystery_helpers.py:read_entries:9 -> mystery_helpers.py:fetch_page:13
```

**Both failed the strict test.** The paths match the source down to the precise call sites. Neither folded file contains a time.sleep frame, so the samples alone cannot identify the native function. The normal detector checks source lines only in target_app.py. This explains the difference in its output for the mystery and original captures respectively.

```text
No matching blocker candidates.
    5353   39.25%  time.sleep                   source line      loop heuristic
```

**Dashboard.** Searching for report highlighted two frames. Zooming into the broad pink report:45 bar showed four nearly equal-width layers above it. Almost every sample in that branch reached fetch_page:13. Hovering over the top bar showed 13,550 samples (92.4% of the full profile). The blocker panel displayed “No matching call paths.”

![Zoomed report path and fetch_page sample count](../evidence/mystery-flamegraph.jpg)

## Demo script

1. Open Administrator PowerShell in the repository and run `.\.venv\Scripts\Activate.ps1`. Confirm `python --version` reports Python 3.15.3. Leave ports 8000 and 8001 available.
2. On a prepared machine with unused output paths, run `python scripts/day10.py all` once. Expect a smoke check, then the default audit, an automatic 250 Hz comparison if required, and two detection runs. Allow about 15 to 26 minutes. Wait for “Review stage complete.” Existing results are protected. For a presentation with saved evidence, skip directly to step 3.
3. Run `Get-Content evidence/overhead-results.json` and inspect every pair, client CPU, control difference and interpretation. If present, use `Get-Content evidence/overhead-250hz.json` for the comparison.
4. Run `python -m tachyonpulse blockers --input evidence/mystery-samples.txt --profile-only --show-stack` and `python -m tachyonpulse blockers --input evidence/chaotic-samples.txt --profile-only --show-stack`. Look for fetch_page:13 and block:40. Repeat both commands without `--profile-only --show-stack` to see the normal detector identify time.sleep only in the original case.
5. Run `python -m tachyonpulse serve` to start the API on 8100. In a second terminal run `Set-Location dashboard`, then `npm ci` on a fresh checkout and `npm run dev -- --host localhost --port 5173 --strictPort`. Open [the dashboard](http://localhost:5173/). Choose the mystery file, search for `report`, click the matching frame and follow its children upward. Compare with `block:40` in the original profile.

## Known gaps

The control variation and near-saturated client leave the overhead target unresolved. The Python stacks locate both callers, but naming the native call requires additional evidence. The loop attribution is heuristic. A wide frame can also represent CPU work or ordinary waiting. See [review concepts](concepts.md).

## Plan for Weeks 3 and 4

Week 3 will compare profiles and explore live updates. Week 4 will focus on hung-process snapshots, dashboard usability and repeatable performance verification.

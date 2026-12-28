# December 28 throughput audit

The Administrator ran `python scripts/day10.py all` in a fresh export of a588c0a. The Day 10 driver called `python benchmarks/overhead.py --pid 8 --smoke` followed by the same command without `--smoke`. The target, load generator and profiler shared one Windows machine. Ten workers alternated /ok and /health after a 10 s warm-up per run. Sampling used the 1 kHz default. The official 30 s observations used 32 s profiler runs with 1 s startup allowance. Each pair reversed order relative to the previous pair.

| Pair | First arm (requests/s) | Second arm (requests/s) |
| --- | --- | --- |
| Audit A/B 1 | baseline 811.49 | profiled 799.69 |
| Audit A/B 2 | profiled 803.39 | baseline 842.19 |
| Audit A/B 3 | baseline 797.94 | profiled 807.12 |
| Audit A/B 4 | profiled 981.04 | baseline 792.24 |
| Audit A/B 5 | baseline 810.89 | profiled 835.56 |
| Audit A/B 6 | profiled 793.57 | baseline 798.07 |
| Audit A/A 1 | control1 879.66 | control2 960.20 |
| Audit A/A 2 | control2 767.81 | control1 750.89 |
| Audit A/A 3 | control1 785.97 | control2 806.97 |
| Audit A/A 4 | control2 950.63 | control1 894.73 |
| Smoke A/B 1 | baseline 756.63 | profiled 720.65 |
| Smoke A/B 2 | profiled 707.72 | baseline 829.31 |
| Smoke A/A 1 | control1 876.04 | control2 825.65 |
| Smoke A/A 2 | control2 766.72 | control1 743.52 |

[Full audit](overhead-results.json) mean ± sample standard deviation in requests/s was 808.80 ± 18.08 baseline and 836.73 ± 72.18 profiled. Controls averaged 827.81 ± 70.32 and 871.40 ± 98.40. Signed loss = 100 × (baseline − profiled) / baseline = −3.45%. The absolute control difference was 5.27%. The client reached 99.2% of one logical processor. The variation exceeds the target. Neither a speedup nor overhead below 2% is established. The small route mix and shared machine limit generalization.

[Smoke](overhead-smoke.json) ran first with 10 s windows. It measured 792.97 baseline and 714.19 profiled requests/s, 9.94% loss and 1.68% control variation. It was a separate functionality check. Only official loss ≥2% triggers the preset 250 Hz repeat, so none ran. All rounds are retained.

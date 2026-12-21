# Comparing profiles in Week 3

The saved help in [profiling-sampling-help.txt](profiling-sampling-help.txt) and fresh Python 3.15.3 `python -m profiling.sampling attach --help` both list `--diff-flamegraph BASELINE`. The [Python documentation](https://docs.python.org/3.15/library/profiling.sampling.html#differential-flame-graphs) shows how to record a binary baseline with `--binary -o baseline.bin` and use `--diff-flamegraph baseline.bin -o diff.html` on the second run. Width represents the current profile and colour encodes the comparison.

TachyonPulse needs to compare two existing folded text files directly. It adds ranked self and inclusive function shares, sample counts, adjustable noise cutoffs and an evidence browser with a searchable comparison table.

## Controlled experiment

The [planned change](../simulator/regression_demo/README.md) was a threefold increase in compute_score loop iterations. The capture helper runs each app separately on port 8002 with the same 60-second load on /work, /render and /ok, and a 20-second collapsed capture. The default thresholds were unchanged.

| Self samples | Before (17,490) | After (18,343) | Change in points |
|---|---:|---:|---:|
| compute_score | 6,136 (35.08%) | 11,595 (63.21%) | +28.13 |
| render_page generator | 4,132 (23.62%) | 2,820 (15.37%) | −8.25 |
| JSONEncoder.encode | 2,937 (16.79%) | 1,759 (9.59%) | −7.20 |
| IocpProactor._poll | 1,182 (6.76%) | 159 (0.87%) | −5.89 |
| render_page | 1,251 (7.15%) | 737 (4.02%) | −3.13 |

The only flagged self regression matched the prediction. Four unchanged functions lost share. The larger scoring workload, route mix and time spent waiting may account for those apparent improvements. We did not measure independent speedups.

With Vite and the local API running, [Compare](../evidence/demo-dashboard.png) showed a wide coral compute_score frame and the same first row as the CLI. Selecting it produced six matching frames. The [HTML report](../evidence/demo-diff.html) opened offline in Chrome with 154 SVG rectangles.

## Reading the comparison

Each side divides counts by its own valid sample total. A move from 20/100 to 50/200 is a rise from 20% to 25%, or +5 percentage points. The ratio is 1.25. A zero baseline has no defined ratio. Self counts the final frame, inclusive counts a function once per stack sample even under recursion. The tree uses inclusive path counts and keeps removed nodes at zero after width.

The defaults require at least 30 combined samples and an absolute change strictly above 2 percentage points. Everything else is marked “within noise”. This is a screening rule, not a confidence interval. New and removed entries keep their own counts. Tree colours describe individual paths, so a function spread over several paths can differ from its row.

Python thread IDs and source line numbers vary across runs. We match Python frames by qualified function name, allowing app_v1.py and app_v2.py to align. Same-named functions in different modules can merge. Renaming or inlining can look like removal or addition. Sampling variance, different route mixes, idle time and throughput can shift shares without a code change. A smaller share alone does not prove a speedup.

The dashboard uses d3-flame-graph 5.0.0's documented setColorMapper. The standalone report embeds JSON, HTML tables and a static SVG flamegraph with hover titles. It needs no external scripts or server. The ignore exception `!evidence/*.html` allows reports to be committed while the general HTML rule remains.

## Capture log and load results

The Administrator PowerShell transcript reported 20,000 samples in 20 seconds for each run. The folded counts below are the denominators used in the report. The gaps of 2,510 and 1,657 agree with the reported profiler error rates after rounding. If failures concentrate in particular functions, normalising cannot correct that bias.

| Measurement | A | B |
|---|---:|---:|
| Valid folded samples | 17,490 | 18,343 |
| Profiler error rate | 12.55% | 8.29% |
| Completed HTTP requests | 17,264 | 10,773 |
| HTTP errors | 0 | 0 |
| Requests per second | 287.59 | 179.38 |
| /work requests | 5,809 | 3,596 |
| /work median latency (ms) | 29.73 | 56.06 |
| /work p95 latency (ms) | 58.24 | 85.86 |

Both runs used the same load settings. Slower responses reduced the number of requests completed in the fixed window. These end-to-end measurements support the direction of the change, but include queueing and other request processing.

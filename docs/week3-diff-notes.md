# Comparing profiles in Week 3

The saved help in [profiling-sampling-help.txt](profiling-sampling-help.txt) and fresh Python 3.15.3 `python -m profiling.sampling attach --help` both list `--diff-flamegraph BASELINE`. The [Python documentation](https://docs.python.org/3.15/library/profiling.sampling.html#differential-flame-graphs) shows how to record a binary baseline with `--binary -o baseline.bin` and use `--diff-flamegraph baseline.bin -o diff.html` on the second run. Width represents the current profile and colour encodes the comparison.

TachyonPulse needs to compare two existing folded text files directly. It adds ranked self and inclusive function shares, sample counts, adjustable noise cutoffs and an evidence browser with a searchable comparison table.

# Can we defend a 2% overhead claim?

Overhead means the cost of measuring something. Here we measured throughput, the number of requests completed per second. We compared the same server without profiling (A) and with profiling (B). An A/A control repeats the comparison with profiling off both times. It tells us how much the result can shift even without changing the profiler.

## Work through the result

In [benchmarks/overhead.py](../../benchmarks/overhead.py), `benchmark` alternates which side runs first. `summarize` computes signed loss. The [December 28 audit](../../evidence/final/audit.md) kept six A/B pairs and four A/A pairs. Each observation lasted 30 seconds after a separate warm-up.

- Baseline 808.80 requests/s. Profiled 836.73 requests/s.
- Loss = 100 × (808.80 − 836.73) / 808.80 = −3.45%.
- The two controls differed by 5.27%, more than the target itself.

A negative loss means the profiled average was higher in this run. It does not prove a speedup. The load generator reached 99.2% of one logical processor and shared the laptop with the server. Only /ok and /health were tested. I would move traffic generation to another computer and repeat the paired measurements.

## Check yourself

1. Why keep a fast profiled round?
2. Is 5.27% a guaranteed error bound?
3. Why didn’t the runner repeat at 250 Hz?

## Answers

<details>
<summary>Reveal after answering aloud</summary>

1. Removing it after seeing the outcome would bias the result. All rounds count.
2. No. It is the observed difference between control means in this experiment.
3. The preset trigger was official signed loss of at least 2%. The separate smoke run does not trigger it.

</details>

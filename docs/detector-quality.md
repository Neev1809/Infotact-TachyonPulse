# Blocker checks for 0.9.0

The Day 18 labelled set was absent at baseline. The smaller checks below use expected function names on the [Day 20 excerpts](../tests/data/day20) and two known blocking sites in a [new recording](../evidence/async-tasks.txt). They do not measure accuracy in production.

| Evaluation unit | Baseline hits / misses / false alarms | Current hits / misses / false alarms |
| --- | --- | --- |
| Five excerpts, one target each | 3 / 0 / 0 | 3 / 0 / 0 |
| Two known sleep sites, exact sleep identification with checkout source | 1 / 1 / 0 | 1 / 1 / 0 |
| Two known sleep sites, locating their hot leaves without source | 2 / 0 / 0 | 2 / 0 / 0 |

The baseline already chose the nearest task marker. Comparing de81330 with the new classifier shows that the only change to folded results is a separate task name field. Replayed all three checks against the archived de81330 package with the unchanged simulator source and against 0.9.0. [Tests](../tests/test_async21.py) check both tasks. The five excerpts matched JSONEncoder.iterencode, score and quote. Waitress and the executor had no loop match. See [Day 20](realistic-targets.md) for the possible extra JSON match in a longer capture.

## Ordered run experiment

CPython run mode invoked the existing block and mystery report coroutines eight times each via [a local driver](../scripts/async_example.py). The folded run reported 3,447 profiler samples, error rate 2.26 and 820 weights with task paths. The two hot leaves each had 407 of 820 (49.63%). Two nested markers separated the parent from demo-block and demo-report. Only the checkout's target_app.py source allowed a sleep label. The hidden mystery call remained unidentified.

A separate Gecko capture reported 3,337 samples and error rate 4.47. Its effective interval was 1.046478 ms. With profile-only analysis, 20 ms selected eight block:40 segments and ten fetch_page:13 segments. At 100 ms neither qualified. Gaps can split a single invocation, so segment counts cannot be read as call counts. The real functions ran directly. This did not exercise HTTP load or external attachment.

The following commands ran in the checkout with the project interpreter. Keep the Gecko export private because it contains absolute paths.

```powershell
.\.venv\Scripts\python.exe -m profiling.sampling run --async-aware --collapsed -o snapshots/task21.txt -m scripts.async_example
.\.venv\Scripts\python.exe -m profiling.sampling run --gecko -o snapshots/ordered21.json -m scripts.async_example
.\.venv\Scripts\python.exe -m tachyonpulse blockers --input snapshots/ordered21.json --profile-only --blocker-threshold 20ms
.\.venv\Scripts\python.exe -m tachyonpulse blockers --input snapshots/ordered21.json --profile-only --blocker-threshold 100ms
```

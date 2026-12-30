# Why compare shares instead of raw counts?

A longer recording can collect more observations of every function. Divide each count by its own recording total to put the two runs on a common scale. Self share counts samples ending at a function. Inclusive share also counts paths passing through it.

## Calculate the change

In [engine.py](../../tachyonpulse/diff/engine.py), `_profile` counts leaves and `diff_profiles` calculates the change. The [final pair](../../evidence/final/analysis.txt) shows the share of samples ending at `compute_score`.

| Recording | Calculation | Self share |
| --- | --- | --- |
| Before | 6,179 / 17,436 | 35.44% |
| After | 11,393 / 18,288 | 62.30% |

Subtracting gives **+26.86 percentage points**. The function crossed both default cutoffs, at least 30 observations combined and a change strictly larger than 2 points in magnitude. These are screening rules, not a statistical confidence test.

The [earlier dashboard files](../week3-diff-notes.md) show +28.13 points. Always identify the files first. Both experiments increased work inside the same function. A change in incoming traffic could also shift its share.

## Check yourself

1. Does a rise of exactly 2 points pass?
2. Can we infer that requests were 26.86% slower?
3. What if two modules use the same function name?

## Answers

<details>
<summary>Reveal after answering aloud</summary>

1. No. The threshold comparison is strict.
2. No. Request latency needs its own measurements under matched traffic.
3. The name normalization in _function can merge them. Inspect the original paths.

</details>

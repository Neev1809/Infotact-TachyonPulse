# What did the sampler actually see?

A stack is a chain of callers. Its last visible frame is the leaf. When a leaf appears often, it gives us a place to investigate. It may be working, waiting or calling something that is missing from the recorded stack.

## Follow two paths

[detector.py](../../tachyonpulse/blocker/detector.py) uses `find_blockers` to group identical paths. It checks for a task marker or a caller associated with the event loop. This second check is a heuristic, a useful clue that can be wrong.

In the [final example](../../evidence/final/analysis.txt), 4,584 of 13,349 observations ended at block:40. That is 34.34%. The helper `_sleep_sites` reads the local [target_app.py](../../simulator/target_app.py) and finds `time.sleep` inside `block`. The source supplies the name.

Now compare [mystery_helpers.py](../../simulator/mystery_helpers.py). The normal detector named no blocker. With `--profile-only`, it reported `fetch_page` at line 13 in 95.20% of samples. Opening the helper shows a 50 ms sleep. The profile alone did not identify it.

A busy JSON decoder may be an expected part of a request. To show harm, measure response delay separately.

## Check yourself

1. Why isn’t 34.34% a single pause length?
2. Why can the larger hotspot be harder to name?
3. What could invalidate the source label?

## Answers

<details>
<summary>Reveal after answering aloud</summary>

1. The share combines observations from many requests. It gives no individual start or end times.
2. The helper hides the operation and is outside the source file inspected by the detector.
3. A different revision of the local simulator could put different code at the same line.

</details>

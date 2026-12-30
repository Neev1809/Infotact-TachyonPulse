# Why does a two-second window arrive late?

A window is one completed recording. Live repeats recordings and sends results through a WebSocket, a connection that stays open for multiple updates. Starting the profiler, finishing a capture and processing rows all take time.

## Follow a viewer

In [live.py](../../tachyonpulse/server/live.py), `Sessions.join` reuses one sampler for a process ID. Two viewers can watch the same capture with different alert thresholds. `LiveSession.run` combines recent completed windows for the rolling view. The default 30-second history has room for up to 15 two-second windows. Older windows expire even when fewer than 15 remain.

[The final stream](../../evidence/final/live.jsonl) contains 29 timestamps over 61.697 seconds. There are 28 gaps, so the average was 61.697 / 28 = **2.203 seconds**. These are server timestamps. A slow browser can take longer to display them.

`LiveSession.publish` holds just one pending update per viewer. New data can replace an older queued message. When the last viewer leaves, `Sessions.leave` cancels the task and waits for cleanup.

## Check yourself

1. Why divide by 28?
2. Can two viewers see different alerts?
3. Does the rolling view guarantee uninterrupted coverage?

## Answers

<details>
<summary>Reveal after answering aloud</summary>

1. The first timestamp starts the first interval. Each remaining timestamp ends one interval.
2. Yes. Each subscription has its own alert evaluator.
3. No. The aggregate combines completed captures, leaving any gaps between them.

</details>

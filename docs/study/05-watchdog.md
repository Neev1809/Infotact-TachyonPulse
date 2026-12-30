# Is a blocker alert the same as a health outage?

An alert asks whether one sampled path keeps taking a large share. A watchdog asks whether a health endpoint answers. A service can be slow while still answering, or a single worker can get stuck while the health endpoint remains responsive.

## Two different clocks

[alerts.py](../../tachyonpulse/server/alerts.py) uses `Alerts.update` to follow each function and path. Two consecutive windows at or above 20% activate the default alert. Three quiet windows clear it. In the [recorded stream](../../evidence/final/live.jsonl) the sleep alert appeared at window 2 and cleared at 19.

[watchdog.py](../../tachyonpulse/watchdog.py) uses `Watchdog.check` to count failed probes. By default it records an incident at the second consecutive failure, waits for a successful check to re-arm, and enforces a minimum gap of 60 seconds between ordinary captures.

In the [automatic rehearsal](../../evidence/final/watchdog.txt), `freeze` in [hang_app.py](../../simulator/hang_app.py) slept for 25 seconds. Eleven timeouts produced one saved incident. Line 37 showed the sleeping call. Health then recovered.

## Check yourself

1. Why did eleven timeouts produce one incident?
2. What if the loop recovers before the second dump?
3. How could a stuck worker escape detection?

## Answers

<details>
<summary>Reveal after answering aloud</summary>

1. The watchdog disarmed after recording. Further failures belonged to the same outage.
2. Thread and async views are taken sequentially and may show different states.
3. The /thread-stuck worker can wait on a lock without preventing the loop from answering /health.

</details>

# Week 4 · Day 14

## Stack dumps on Windows

Python 3.15.3 reported the following syntax from `python -m profiling.sampling dump --help`.

```text
python -m profiling.sampling dump [-h] [-a] [--native] [--no-gc] [--opcodes] [--async-aware] [--async-mode {running,all}] [--blocking] pid
```

The default is the main thread. Use -a or --all-threads for every thread. The other switches add native markers, suppress GC markers, display bytecodes, reconstruct tasks (running or all), or stop threads while reading. The watchdog leaves blocking mode off. The installed CLI rejects all-threads with async-aware, so each incident has two consecutive views. Their frames can differ because time passes between reads.

```powershell
python -m profiling.sampling dump --all-threads 17484
python -m profiling.sampling dump --async-aware --async-mode all 17484
```

The [healthy thread dump](../evidence/hang-normal.txt) ends at Windows IocpProactor._poll waiting for completion events. During both freezes the thread view showed the following source location.

```text
  File "simulator\hang_app.py", line 37, in freeze
    time.sleep(25)
```

Both commands returned 0 during each freeze. The first task view included waiting tasks but did not show the sleep line. The all-thread view supplied that evidence. The snapshot is human-readable text with source lines, so the dashboard uses a searchable text viewer. There are no folded stack counts to plot.

## Watchdog experiment

The demo on port 8003 used PID 17484. Health checks ran every 2 seconds with a 2-second timeout, two consecutive failures and a minimum interval of 60 seconds between incident starts. The two 25-second freezes began 67 seconds apart. Times below are UTC on 23 December 2026, measured from the client just before calling /freeze.

| Request start | Dump started after | Dump finished after | Recovery logged | Snapshots |
| --- | ---: | ---: | --- | ---: |
| 18:12:02.317 | 6.10 s | 7.45 s | 18:12:27.512 | 1 |
| 18:13:09.689 | 4.38 s | 5.02 s | 18:13:34.808 | 1 |

The watchdog re-armed after both incidents. GET /thread-stuck then returned `{"stuck":true}`. Health polls continued to succeed with no third incident. The manual all-thread dump showed simulator/hang_app.py line 42 in wait_forever at `gate.acquire()`. A health check alone cannot detect this lock wait.

The [first incident text](../evidence/hung-sample.txt) and [metadata](../evidence/hung-sample.json) are reviewed copies. I replaced home-directory prefixes, shortened the interpreter path and normalized blank lines. Raw snapshots and logs stay in the Git-ignored snapshots directory. They can expose code, internal paths and URL parameters. Review and redact before sharing. The default retention is 20 incidents. A vanished PID gets metadata only. The dump timeout covers both subprocesses together.

The Snapshots tab showed both incidents newest first and highlighted the literal time.sleep(25) match in the newer one.

## Live alerts

I ran `python simulator/load.py --duration 95 --concurrency 10 --routes /ok /block` against the original target (PID 13692). All 3,366 requests succeeded, including 1,698 to /block. The server used a 20% threshold and two consecutive qualifying windows. The first visible alert arrived in window 2 about 5.30 seconds after clicking Connect, including browser automation time. It named time.sleep with 94.97% of samples. Clicking the banner searched for target_app.py:block:40. The screenshot shows window 4.

![Live alert and selected frame](../evidence/live-alert.png)

The detector uses the same find_blockers candidates as Day 13. The event-loop attribution is heuristic and the sleep label comes from simulator source. Percentages are sample shares, never milliseconds. No other alerts appeared during this check. After traffic ended the banner disappeared and the history showed cleared by window 30. The rule requires three consecutive quiet windows. History retains the last qualifying percentage and times, plus up to 30 cleared entries per connection.

Applying a new threshold reconnects this viewer and resets its history. I verified a 35% setting on a fresh window. Other viewers can use different thresholds while sharing the underlying sampler.

## Week 4 progress

The watchdog, alert controls and searchable snapshot browser are working. Remaining work includes search filtering, HTML report polish and final review preparation.

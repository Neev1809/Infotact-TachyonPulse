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

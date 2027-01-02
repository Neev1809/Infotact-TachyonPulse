"""Operator-only regression, soak and final latency measurements on local services."""
import json
import os
import statistics
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import httpx
import psutil
from websockets.sync.client import connect

from scripts.check_targets import service, stop
from scripts.day20 import log, owner, run
from tachyonpulse.sampler.attach import is_admin

PY = sys.executable
CLI = [PY, "-m", "tachyonpulse"]


@contextmanager
def background(command, output):
    with output.open("wb") as stream:
        process = psutil.Popen(command, stdout=stream, stderr=subprocess.STDOUT)
        try:
            yield process
        finally:
            stop(process)


def watch(folder, pid, url):
    return background([*CLI, "watch", "--pid", str(pid), "--health-url", url+"/health",
                       "--out", str(folder)], folder/"watch.log")


def summary(rows):
    return {key: [min(values), statistics.mean(values), max(values)]
            for key in ("rss", "cpu", "sockets", "children", "db_bytes", "max_gap")
            for values in [[row[key] for row in rows]]}


def stream(folder, backend, pid, minutes, load, watcher):
    rows = []
    alerts = set()
    with connect(f"ws://127.0.0.1:8211/ws/live?pid={pid}", proxy=None,
                 origin="http://127.0.0.1:8211", max_size=32 << 20) as socket:
        start = last = time.monotonic()
        gaps = []
        backend.cpu_percent()
        while len(rows) < minutes:
            if watcher.poll() is not None or (load.poll() is not None and minutes == 60):
                raise RuntimeError("Watchdog or soak traffic stopped early")
            message = json.loads(socket.recv(timeout=30))
            if message["type"] == "status":
                continue
            if message["type"] != "snapshot":
                raise RuntimeError(message["message"])
            now = time.monotonic()
            alerts.update((a["function"], a["state"]) for a in message["alerts"])
            gaps.append(now-last)
            last = now
            if now-start >= (len(rows)+1)*60:
                row = {"seconds": now-start, "rss": backend.memory_info().rss, "cpu": backend.cpu_percent(),
                       "sockets": len(backend.net_connections("tcp")), "children": len(backend.children(recursive=True)),
                       "db_bytes": (folder/"history.sqlite3").stat().st_size, "max_gap": max(gaps),
                       "gaps": gaps, "updates": message["seq"], "alerts": sorted(alerts)}
                rows.append(row)
                log(folder, json.dumps(row))
                gaps = []
    log(folder, json.dumps(summary(rows)))


def live(folder, pid, url, minutes):
    folder.mkdir()
    os.environ["TACHYON_HISTORY_DB"] = str((folder/"history.sqlite3").resolve())
    duration = 3630 if minutes == 60 else 240
    traffic = [PY, "simulator/load.py", "--base-url", url, "--duration", str(duration),
               "--concurrency", "4", "--routes", "/ok", "/block"]
    with (service([*CLI, "serve", "--port", "8211", "--history"], 8211) as (server, _),
          watch(folder, pid, url) as watcher, background(traffic, folder/"load.log") as load):
        stream(folder, owner(server, 8211), pid, minutes, load, watcher)
        time.sleep(2)
        run(folder, [*CLI, "history", "list"])


def hangs(folder):
    folder.mkdir()
    with (service([PY, "simulator/hang_app.py"], 8003) as (proc, url),
          watch(folder, owner(proc, 8003).pid, url)):
        time.sleep(5)
        with httpx.Client(base_url=url, timeout=40, trust_env=False) as client:
            log(folder, client.get("/thread-stuck").raise_for_status().text)
            time.sleep(9)
            log(folder, f"After worker stall: {len(list(folder.glob('hung-*.json')))}")
            client.get("/freeze").raise_for_status()
            time.sleep(6)
            log(folder, f"After freeze: {len(list(folder.glob('hung-*.json')))}")


def main():
    if not is_admin():
        raise SystemExit("Run in Administrator PowerShell from a fresh checkout")
    root = Path("snapshots") / datetime.now().strftime("day22-%Y%m%d-%H%M%S")
    root.mkdir(parents=True)
    log(root, str(root))
    subprocess.run([PY, "-m", "scripts.day21"], check=True)
    hangs(root/"hang")
    with service([PY, "simulator/target_app.py"], 8000) as (target, url):
        pid = owner(target, 8000).pid
        traffic = [PY, "simulator/load.py", "--base-url", url, "--duration", "50",
                   "--concurrency", "4", "--routes", "/ok", "/block"]
        with background(traffic, root/"load.log"):
            time.sleep(2)
            run(root, [*CLI, "dump", "--pid", str(pid), "--async-aware", "--out", str(root/"dump.txt")])
            for fmt in ("collapsed", "gecko"):
                path = str(root/f"chaotic-{fmt}.txt")
                run(root, [*CLI, "attach", "--pid", str(pid), "--format", fmt, "--duration", "5", "--out", path])
                flags = ["--blocker-threshold", "20ms"] if fmt == "gecko" else []
                run(root, [*CLI, "blockers", "--input", path, *flags])
        live(root/"regression", pid, url, 5)
        live(root/"soak", pid, url, 60)
    with service([PY, "simulator/target_app.py"], 8000) as (target, url):
        subprocess.run([PY, "-m", "benchmarks.overhead", "--pid", str(owner(target, 8000).pid),
                        "--output", str(root/"overhead.json")], check=True)
    log(root, "Completed. Review measurements and individual command results.")


if __name__ == "__main__":
    main()

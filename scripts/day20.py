"""Operator-run local trials. Preserve partial results under ignored snapshots/."""
import asyncio
import json
import os
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import httpx
import psutil
from websockets.sync.client import connect

from scripts.check_targets import TARGETS, command, service, stop
from tachyonpulse.history import History
from tachyonpulse.sampler.attach import build_attach_command, is_admin
from tachyonpulse.watchdog import Watchdog

PY = sys.executable


def log(folder, text):
    print(text, flush=True)
    with (folder / "trial.log").open("a", encoding="utf-8") as out:
        print(text, file=out)


def run(folder, args):
    result = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=60, check=False)
    log(folder, f"{args[1:]} exit {result.returncode}\n{result.stdout}{result.stderr}")
    return result.returncode == 0


@contextmanager
def traffic(folder, name, url, seconds):
    with (folder / (name + "-load.log")).open("wb") as stream:
        load = psutil.Popen([PY, "simulator/load.py", "--base-url", url, "--duration", str(seconds),
                             "--concurrency", "4", "--routes", "/work", "/health"],
                            stdout=stream, stderr=subprocess.STDOUT)
        try:
            time.sleep(2)
            if load.poll() is not None:
                raise RuntimeError("Load failed to start")
            yield load
        finally:
            stop(load)


def owner(proc, port):
    for p in [proc, *proc.children(recursive=True)]:
        try:
            if any(c.laddr.port == port and c.status == "LISTEN" for c in p.net_connections("tcp")):
                return p
        except psutil.NoSuchProcess:
            continue
    raise RuntimeError("Unable to verify listener ownership")


def target_pid(proc, url):
    pid = httpx.get(url+"/health", trust_env=False, timeout=15).raise_for_status().json()["pid"]
    if pid not in {p.pid for p in [proc, *proc.children(recursive=True)]}:
        raise RuntimeError("Unexpected target PID")
    return pid


async def watch(folder, url, pid):
    monitor = Watchdog(pid, url+"/health", out=folder, interval=2, timeout=2)
    async with httpx.AsyncClient(trust_env=False) as client:
        for _ in range(3):
            if not await monitor.check(client):
                break
            await asyncio.sleep(2)
    log(folder, f"Health failures {monitor.failed}, automatic snapshots {monitor.snapshots}")
    if not monitor.snapshots:
        log(folder, "No automatic snapshot. Testing the recorder directly, not a health outage.")
        await monitor.record("manual diagnostic")


def stream(folder, pid, backend, seconds, load):
    with connect(f"ws://127.0.0.1:8211/ws/live?pid={pid}", origin="http://127.0.0.1:8211",
                 proxy=None, max_size=32 << 20) as socket:
        start = time.monotonic()
        backend.cpu_percent()
        samples = []
        while time.monotonic() - start < seconds:
            if load.poll() is not None:
                raise RuntimeError("Traffic stopped before the end of the measurement")
            message = json.loads(socket.recv(timeout=30))
            if message["type"] == "status":
                continue
            if message["type"] != "snapshot":
                raise RuntimeError(message["message"])
            elapsed = time.monotonic()-start
            samples.append((elapsed, backend.cpu_percent(), backend.memory_info().rss))
            if len(samples) == 1:
                (folder / f"live-{pid}.json").write_text(json.dumps(message), encoding="utf-8")
                log(folder, f"Live PID {pid}, samples {message['total_samples']}")
            if len(samples) % 30 == 0:
                log(folder, f"{elapsed:.1f}s elapsed, {len(samples)} updates")
        return samples


def trial(root, name, port, backend):
    folder = root / name
    folder.mkdir()
    with service(command(name), port) as (proc, url):
        pid = target_pid(proc, url)
        log(folder, f"{name} responding PID {pid}")
        with traffic(folder, name, url, 100) as load:
            if name == "workers":
                run(folder, [PY, "-m", "tachyonpulse", "find", "--port", str(port)])
                parent = psutil.Process(pid).parent()
                if parent and parent in proc.children(recursive=True) and "uvicorn" in parent.cmdline():
                    run(folder, build_attach_command(parent.pid, 5, folder/"parent.txt", ["--collapsed"]))
                else:
                    log(folder, "Could not verify supervisor. Parent attach skipped.")
            path = folder / "profile.txt"
            flags = ["--collapsed", "--all-threads"]
            if run(folder, build_attach_command(pid, 10, path, flags)):
                run(folder, [PY, "-m", "tachyonpulse", "blockers", "--input", str(path)])
                run(folder, [PY, "-m", "tachyonpulse", "report", "--input", str(path),
                             "--out", str(folder / "report.html")])
            try:
                stream(folder, pid, backend, 6, load)
            finally:
                asyncio.run(watch(folder, url, pid))


def measure(root):
    db = History(root / "history.sqlite3")
    os.environ["TACHYON_HISTORY_DB"] = str(db.path.resolve())
    with service(command("pool"), 8205) as (target, url), service(
            [PY, "-m", "tachyonpulse", "serve", "--port", "8211", "--history"], 8211) as (server, _):
        backend = owner(server, 8211)
        pid = target_pid(target, url)
        with traffic(root, "measurement", url, 1215) as load:
            samples = stream(root, pid, backend, 1200, load)
        time.sleep(2)
        with db.open() as conn:
            windows = conn.execute("SELECT count(*) FROM windows").fetchone()[0]
            stacks = conn.execute("SELECT count(*) FROM stacks").fetchone()[0]
        if not windows:
            raise RuntimeError("No history windows written")
        size = db.path.stat().st_size
        elapsed = samples[-1][0]
        metrics = {"seconds": elapsed, "updates": len(samples), "windows": windows, "stacks": stacks,
                   "bytes": size, "bytes_per_day_if_uncapped": size*86400/elapsed,
                   "peak_rss": max(s[2] for s in samples), "mean_cpu": sum(s[1] for s in samples)/len(samples)}
        (root/"samples.json").write_text(json.dumps(samples))
        log(root, json.dumps(metrics))


def main():
    if not is_admin():
        raise SystemExit("Run from Administrator PowerShell.")
    root = Path("snapshots") / datetime.now().strftime("day20-%Y%m%d-%H%M%S")
    root.mkdir(parents=True)
    log(root, str(root))
    with service([PY, "-m", "tachyonpulse", "serve", "--port", "8211"], 8211) as (server, _):
        backend = owner(server, 8211)
        for port, name in TARGETS.items():
            try:
                trial(root, name, port, backend)
            except (OSError, RuntimeError, ValueError, httpx.HTTPError, psutil.Error,
                    subprocess.SubprocessError) as error:
                log(root, f"{name}: {error!r}")
    measure(root)
    log(root, "Finished. Review all trial logs before reporting results.")


if __name__ == "__main__":
    main()

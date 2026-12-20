"""Run the Windows review from the repository root in Administrator PowerShell."""

import argparse
from contextlib import contextmanager
import ctypes
import json
from pathlib import Path
import subprocess
import sys
from threading import Thread
import time

import psutil

PY = sys.executable
OUT = Path("evidence")


def drain(stream):
    for _ in stream:
        pass


@contextmanager
def target(script, port):
    process = subprocess.Popen([PY, f"simulator/{script}.py"], stdout=subprocess.PIPE, text=True)
    try:
        line = process.stdout.readline().strip()
        print(line, flush=True)
        if not line.startswith("Target app PID: "):
            sys.exit("Target failed to start.")
        target_pid = int(line.split()[-1])
        server = psutil.Process(target_pid)
        Thread(target=drain, args=(process.stdout,), daemon=True).start()
        for _ in range(100):
            if process.poll() is not None or not server.is_running():
                sys.exit(f"Target exited. Check port {port}.")
            if any(c.status == psutil.CONN_LISTEN and c.laddr.port == port
                   for c in server.net_connections(kind="tcp")):
                yield str(target_pid)
                return
            time.sleep(0.1)
        sys.exit("Server did not become ready.")
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait()


def run(*args):
    print("python", *args, flush=True)
    subprocess.run([PY, *args], check=True)


def capture(pid, name, port, routes=()):
    file = OUT / f"{name}-samples.txt"
    if file.exists():
        sys.exit(f"Existing {file} preserved. Move it before repeating.")
    command = [PY, "simulator/load.py", "--duration", "60", "--base-url", f"http://127.0.0.1:{port}"]
    if routes:
        command.extend(["--routes", *routes])
    load = subprocess.Popen(command)
    try:
        time.sleep(3)
        if load.poll() is not None:
            sys.exit("Load ended before capture.")
        run("-m", "tachyonpulse", "attach", "--pid", pid, "--duration", "15",
            "--format", "collapsed", "--out", str(file))
        run("-m", "tachyonpulse", "blockers", "--input", str(file), "--profile-only", "--show-stack")
        if load.wait(timeout=85):
            sys.exit("Load failed. Preserve the capture for investigation.")
    finally:
        if load.poll() is None:
            load.terminate()
            load.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["all", "smoke", "audit", "lower", "detect", "mystery"])
    stage = parser.parse_args().stage
    if not ctypes.windll.shell32.IsUserAnAdmin():
        sys.exit("Run from Administrator PowerShell.")
    OUT.mkdir(exist_ok=True)
    if stage != "mystery":
        with target("target_app", 8000) as pid:
            audit = ["benchmarks/overhead.py", "--pid", pid]
            if stage in ("all", "smoke"):
                run(*audit, "--smoke")
            if stage in ("all", "audit"):
                smoke = json.loads((OUT / "overhead-smoke.json").read_text())
                if not smoke["smoke"] or "interpretation" not in smoke["summary"]:
                    sys.exit("Smoke check incomplete.")
                run(*audit)
            if stage in ("all", "audit", "lower"):
                result = json.loads((OUT / "overhead-results.json").read_text())
                if result["summary"]["ab"]["difference_pct"] >= 2:
                    run(*audit, "--sampling-rate", "250hz")
            if stage in ("all", "detect"):
                capture(pid, "chaotic", 8000)
    if stage in ("all", "detect", "mystery"):
        with target("mystery_app", 8001) as pid:
            capture(pid, "mystery", 8001, ["/fast-a", "/fast-b", "/fast-c", "/report"])
    print("Review stage complete.")


if __name__ == "__main__":
    main()

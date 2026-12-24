"""Run the Week 1 capture from Administrator PowerShell in the project root."""

import argparse
import ctypes
import subprocess
import sys
import time
from pathlib import Path
from threading import Thread

import psutil


def drain(stream):
    # Uvicorn writes access logs here. An unread full pipe stalls the server.
    for _ in stream:
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--day8-smoke", action="store_true",
                      help="Compare async stacks under 60s load, then run two short overhead pairs")
    mode.add_argument("--compare-async", action="store_true",
                        help="Compare two main-thread profiles with and without task reconstruction")
    args = parser.parse_args()
    if not ctypes.windll.shell32.IsUserAnAdmin():
        sys.exit("Open Administrator PowerShell to run the Week 1 capture.")
    destinations = [
        ("attach", "samples.txt", ["--duration", "15"]),
        ("dump", "snapshot.txt", []),
        ("attach", "stacks.txt", ["--duration", "15", "--format", "collapsed", "--all-threads"]),
    ]
    smoke = args.day8_smoke
    if args.compare_async or smoke:
        common = ["--duration", "15", "--format", "collapsed"]
        destinations = [
            ("attach", "baseline-samples.txt" if smoke else "baseline.txt", common),
            ("attach", "async-samples.txt" if smoke else "async.txt", [*common, "--async-aware"]),
        ]
    folder = Path("evidence")
    folder.mkdir(exist_ok=True)
    if smoke and (folder / "overhead-results.json").exists():
        sys.exit("Preserve the existing overhead-results.json before repeating.")
    for _, name, _ in destinations:
        if (folder / name).exists():
            sys.exit(f"Preserve the existing {folder / name} elsewhere before repeating.")

    server = subprocess.Popen([sys.executable, "simulator/target_app.py"],
                              stdout=subprocess.PIPE, text=True)
    load = None
    try:
        line = server.stdout.readline().strip()
        print(line, flush=True)
        if not line.startswith("Target app PID: "):
            sys.exit("Could not read the target PID.")
        target = psutil.Process(int(line.split()[-1]))
        Thread(target=drain, args=(server.stdout,), daemon=True).start()
        for _ in range(50):
            if server.poll() is not None or not target.is_running():
                sys.exit("Target exited before startup. Check port 8000.")
            if any(c.status == psutil.CONN_LISTEN and c.laddr.port == 8000
                   for c in target.net_connections(kind="tcp")):
                break
            time.sleep(0.2)
        else:
            sys.exit("Target did not start listening on port 8000.")

        duration = "60" if smoke else "90"
        load = subprocess.Popen([sys.executable, "simulator/load.py",
                                 "--duration", duration, "--concurrency", "10"])
        time.sleep(3)
        for action, name, flags in destinations:
            if load.poll() is not None or not target.is_running():
                sys.exit("Traffic or target ended before capture.")
            path = folder / name
            args = ["-m", "tachyonpulse", action, "--pid", str(target.pid),
                    *flags, "--out", path.as_posix()]
            print("python", *args, flush=True)
            if subprocess.run([sys.executable, *args], check=False).returncode:
                sys.exit(f"{action} failed. See the diagnostic above.")
            if not path.is_file() or not path.stat().st_size:
                sys.exit(f"Missing or empty capture: {path}")
            print(path, path.stat().st_size, "bytes", flush=True)
        print(f"Profiles saved. Wait for the {duration}-second load summary.", flush=True)
        if load.wait(timeout=110):
            sys.exit("Load generator failed.")
        if smoke:
            command = [sys.executable, "benchmarks/overhead.py", "--pid", str(target.pid),
                       "--seconds", "10", "--rounds", "2", "--smoke"]
            if subprocess.run(command, check=False).returncode:
                sys.exit("Smoke check failed. The capture files are preserved.")
    finally:
        for process in (load, server):
            if process is not None and process.poll() is None:
                process.terminate()
                process.wait()


if __name__ == "__main__":
    main()

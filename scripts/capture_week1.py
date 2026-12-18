"""Run the Week 1 capture from Administrator PowerShell in the project root."""

import argparse
import ctypes
from pathlib import Path
import subprocess
import sys
from threading import Thread
import time

import psutil


def drain(stream):
    # Uvicorn writes access logs here. An unread full pipe stalls the server.
    for _ in stream:
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare-async", action="store_true",
                        help="Compare two main-thread profiles with and without task reconstruction")
    args = parser.parse_args()
    if not ctypes.windll.shell32.IsUserAnAdmin():
        sys.exit("Open Administrator PowerShell to run the Week 1 capture.")
    destinations = [
        ("attach", "samples.txt", ["--duration", "15"]),
        ("dump", "snapshot.txt", []),
        ("attach", "stacks.txt", ["--duration", "15", "--format", "collapsed", "--all-threads"]),
    ]
    if args.compare_async:
        common = ["--duration", "15", "--format", "collapsed"]
        destinations = [
            ("attach", "baseline.txt", common),
            ("attach", "async.txt", [*common, "--async-aware"]),
        ]
    folder = Path("evidence")
    folder.mkdir(exist_ok=True)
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

        load = subprocess.Popen([sys.executable, "simulator/load.py",
                                 "--duration", "90", "--concurrency", "10"])
        time.sleep(3)
        for action, name, flags in destinations:
            if load.poll() is not None or not target.is_running():
                sys.exit("Traffic or target ended before capture.")
            path = folder / name
            args = ["-m", "tachyonpulse", action, "--pid", str(target.pid),
                    *flags, "--out", path.as_posix()]
            print("python", *args, flush=True)
            if subprocess.run([sys.executable, *args]).returncode:
                sys.exit(f"{action} failed. See the diagnostic above.")
            if not path.is_file() or not path.stat().st_size:
                sys.exit(f"Missing or empty capture: {path}")
            print(path, path.stat().st_size, "bytes", flush=True)
        print("Profiles saved. Wait for the 90-second load summary.", flush=True)
        if load.wait(timeout=110):
            sys.exit("Load generator failed.")
    finally:
        for process in (load, server):
            if process is not None and process.poll() is None:
                process.terminate()
                process.wait()


if __name__ == "__main__":
    main()

"""Windows demo supervisor. Keep logs and transient dumps in the ignored folder."""
import argparse
import msvcrt
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx
import psutil

from tachyonpulse.sampler.attach import is_admin


def listener(port):
    return next((conn.pid for conn in psutil.net_connections("tcp")
                 if conn.status == psutil.CONN_LISTEN and conn.laddr.port == port), None)


def stop_owned(owned):
    for proc in owned:
        try:
            proc.kill()
        except psutil.NoSuchProcess:
            pass
    _, alive = psutil.wait_procs(list(owned), timeout=8)
    return {p.pid for p in alive if p.is_running()}


def restart_demo(pid):
    # Recover only a matching supervisor in this checkout, never a port owner.
    if not psutil.pid_exists(pid):
        # A closed console can orphan CREATE_NO_WINDOW children on Windows.
        expected = {
            "simulator/target_app.py": Path.cwd(),
            "simulator/load.py": Path.cwd(),
            "simulator/hang_app.py": Path.cwd(),
            "node_modules/vite/bin/vite.js": Path.cwd() / "dashboard",
            "-m tachyonpulse serve": Path.cwd(),
            "-m tachyonpulse watch": Path.cwd(),
        }
        owned = set()
        for child in psutil.process_iter(["ppid"]):
            if child.info["ppid"] != pid:
                continue
            try:
                args = child.cmdline()[1:]
                key = " ".join(args[:3]) if args[:1] == ["-m"] else next(iter(args), "")
                if expected.get(key) == Path(child.cwd()).resolve():
                    owned.update([child, *child.children(recursive=True)])
            except psutil.NoSuchProcess:
                continue
        if stop_owned(owned):
            raise RuntimeError("Could not stop previous demo children.")
        print(f"Stopped {len(owned)} verified demo processes.", flush=True)
        return
    previous = psutil.Process(pid)
    if (previous.cmdline()[1:3] != ["-m", "scripts.demo"]
            or Path(previous.cwd()).resolve() != Path.cwd().resolve()
            or previous.pid == psutil.Process().pid):
        raise RuntimeError("Refusing to restart an unrelated process.")
    owned = {previous, *previous.children(recursive=True)}
    if stop_owned(owned):
        raise RuntimeError("Could not stop previous demo.")
    print("Previous demo stopped.", flush=True)


def read_key(seconds, choices=None):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if msvcrt.kbhit():
            key = msvcrt.getwch()
            if key in ("\x00", "\xe0"):
                msvcrt.getwch()  # Consume the second part of an extended key.
                if choices is not None:
                    continue
            if choices is None or key.lower() in choices:
                return key.lower()
        time.sleep(0.1)
    return ""


def run():
    if not is_admin() or sys.version_info[:2] != (3, 15):
        raise SystemExit("Use Python 3.15 in Administrator PowerShell.")
    parser = argparse.ArgumentParser()
    parser.add_argument("--automatic", action="store_true")
    parser.add_argument("--restart-demo", type=int)
    args = parser.parse_args()
    if args.restart_demo:
        restart_demo(args.restart_demo)
    folder = Path("snapshots") / datetime.now().strftime("demo-%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    processes = []
    urls = {8000: "/health", 8003: "/health", 8100: "/api/snapshots", 5173: "/"}

    def say(message):
        print(message, flush=True)
        with (folder / "summary.log").open("a", encoding="utf-8") as log:
            print(message, file=log)

    def start(label, args, port=None, cwd="."):
        if port and listener(port):
            raise RuntimeError(f"Port {port} already in use. Stop the existing service first.")
        with (folder / (label + ".log")).open("wb") as log:
            proc = psutil.Popen(args, cwd=cwd, stdout=log, stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        processes.append(proc)
        say(f"{label} launcher PID {proc.pid}")
        if not port:
            return proc
        host = "localhost" if port == 5173 else "127.0.0.1"
        deadline = time.monotonic() + 35
        while proc.poll() is None and time.monotonic() < deadline:
            try:
                response = httpx.get(f"http://{host}:{port}{urls[port]}", timeout=1, trust_env=False)
                owner = listener(port)
                if response.is_success and owner in {p.pid for p in [proc, *proc.children(recursive=True)]}:
                    say(f"{label} listening PID {owner}")
                    return str(owner)
            except httpx.HTTPError:
                pass
            time.sleep(0.25)
        raise RuntimeError(f"Cannot start {label}. Inspect {folder}/{label}.log")

    python = sys.executable
    try:
        say(f"Demo supervisor PID {psutil.Process().pid}")
        target = start("target", [python, "simulator/target_app.py"], 8000)
        import os
        os.environ["TACHYON_ORIGINS"] = "http://localhost:5173"
        start("backend", [python, "-m", "tachyonpulse", "serve"], 8100)
        start("dashboard", [shutil.which("node.exe"), "node_modules/vite/bin/vite.js",
                            "--host", "localhost", "--port", "5173", "--strictPort"], 5173, "dashboard")
        load = start("load", [python, "simulator/load.py", "--duration", "600",
                             "--concurrency", "10", "--routes", "/block", "/ok"])
        time.sleep(1)
        if load.poll() is not None:
            raise RuntimeError("Load generator stopped. Inspect load.log.")
        say(f"Open http://localhost:5173/ and choose Live. Connect to PID {target}.")
        say("Find /block. Wait for the time.sleep alert, select it, try Filter and export the profile.")
        if not args.automatic:
            say("Also demonstrate the watchdog on a separate app? Press Y within 60s or N to skip.")
        choice = "y" if args.automatic else read_key(60, ("y", "n"))
        if choice == "y":
            pid = start("hang", [python, "simulator/hang_app.py"], 8003)
            watcher = start("watch", [python, "-m", "tachyonpulse", "watch", "--pid", pid,
                                     "--health-url", "http://127.0.0.1:8003/health"])
            for _ in range(60):
                if "healthy" in (folder / "watch.log").read_text(errors="replace"):
                    break
                if watcher.poll() is not None:
                    raise RuntimeError("Watchdog stopped.")
                time.sleep(0.25)
            else:
                raise RuntimeError("Watchdog did not start polling.")
            say("Freezing port 8003 for 25 seconds. Check the Snapshots tab.")
            httpx.get("http://127.0.0.1:8003/freeze", timeout=40, trust_env=False).raise_for_status()
            time.sleep(3)
            result = (folder / "watch.log").read_text(errors="replace")
            if " saved" not in result or "recovered" not in result:
                raise RuntimeError("Snapshot or recovery missing. Inspect watch.log.")
            say("Snapshot saved and watchdog recovered.")
        elif choice == "n":
            say("Watchdog skipped by request (N).")
        else:
            say("Watchdog skipped after 60 seconds without Y or N. Use -Automatic to include it.")
        if args.automatic:
            say("Automatic mode will stop in 15 seconds.")
            time.sleep(15)
        else:
            say("Press any key here to stop all demo processes. Auto-stop in 5 minutes.")
            read_key(300)
    finally:
        owned = set()
        for proc in reversed(processes):
            try:
                owned.update(proc.children(recursive=True))
            except psutil.NoSuchProcess:
                pass
            owned.add(proc)
        remaining = stop_owned(owned)
        remaining.update(owner for port in urls if (owner := listener(port)) in {p.pid for p in owned})
        say(f"Checked {len(owned)} owned processes. Remaining PIDs {sorted(remaining)}")
        if remaining:
            raise RuntimeError("Cleanup incomplete.")


if __name__ == "__main__":
    run()

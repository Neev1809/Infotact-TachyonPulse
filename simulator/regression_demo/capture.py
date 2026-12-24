"""Collect two matched folded profiles from the repo root on Windows."""
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

PY = sys.executable
URL = "http://127.0.0.1:8002"


def capture(version, label):
    output = Path(f"evidence/demo-{label}.txt")
    if output.exists():
        raise FileExistsError(output)
    app = Path(__file__).with_name(f"app_v{version}.py")
    with subprocess.Popen([PY, str(app)], stdout=subprocess.PIPE, text=True) as server:
        try:
            # On Windows a venv launcher may have a different PID.
            pid = int(server.stdout.readline().strip().removeprefix("PID "))
            print(f"{label} PID {pid}", flush=True)
            for _ in range(60):
                if server.poll() is not None:
                    raise RuntimeError("App exited at startup")
                try:
                    with urllib.request.urlopen(URL + "/ok", timeout=1):
                        break
                except OSError:
                    time.sleep(.2)
            else:
                raise RuntimeError("App did not start")
            load = [PY, "simulator/load.py", "--base-url", URL, "--duration", "60",
                    "--routes", "/work", "/render", "/ok"]
            with subprocess.Popen(load) as traffic:
                time.sleep(5)
                if traffic.poll() is not None or server.poll() is not None:
                    raise RuntimeError("Load or app ended early")
                subprocess.run([PY, "-m", "tachyonpulse", "attach", "--pid", str(pid),
                                "--duration", "20", "--format", "collapsed", "--out",
                                str(output)], check=True)
                if traffic.wait():
                    raise RuntimeError("Load failed")
        finally:
            if server.poll() is None:
                subprocess.run(["taskkill", "/PID", str(server.pid), "/T", "/F"], check=True)


if __name__ == "__main__":
    capture(1, "before")
    capture(2, "after")

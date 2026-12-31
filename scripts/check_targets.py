"""Local workload smoke test. No attachment or elevation."""
import subprocess
import sys
import time
from contextlib import contextmanager

import httpx
import psutil


def command(name):
    if name == "workers":
        return [sys.executable, "-m", "uvicorn", "simulator.realistic.workers.app:app",
                "--workers", "2", "--host", "127.0.0.1", "--port", "8204", "--no-access-log"]
    return [sys.executable, f"simulator/realistic/{name}/app.py"]


def stop(proc):
    try:
        children = proc.children(recursive=True)
    except psutil.NoSuchProcess:
        children = []
    for child in [proc, *children]:
        try:
            child.terminate()
        except psutil.NoSuchProcess:
            pass
    _, alive = psutil.wait_procs([proc, *children], timeout=5)
    if alive:
        raise RuntimeError(f"Remaining PIDs: {[p.pid for p in alive]}")


@contextmanager
def service(cmd, port):
    url = f"http://127.0.0.1:{port}"
    if any(c.laddr.port == port and c.status == "LISTEN" for c in psutil.net_connections("tcp")):
        raise RuntimeError(f"Port {port} already in use")
    proc = psutil.Popen(cmd, stdout=subprocess.DEVNULL)
    try:
        for _ in range(150):
            if proc.poll() is not None:
                raise RuntimeError(f"Service exited with {proc.returncode}")
            if any(c.laddr.port == port and c.status == "LISTEN"
                   for c in psutil.net_connections("tcp")):
                yield proc, url
                return
            time.sleep(.1)
        raise RuntimeError(f"Startup timed out: {port}")
    finally:
        stop(proc)


TARGETS = dict(enumerate(("catalog", "aio", "wsgi", "workers", "pool"), 8201))


def smoke():
    for port, name in TARGETS.items():
        with service(command(name), port) as (proc, url):
            seen = set()
            with httpx.Client(base_url=url, timeout=15, trust_env=False,
                              headers={"Connection": "close"}) as client:
                for _ in range(24 if name == "workers" else 1):
                    seen.add(client.get("/health").raise_for_status().json()["pid"])
                    response = client.get("/work").raise_for_status().json()
                    if name == "workers":
                        seen.add(response["pid"])
                    elif name == "catalog":
                        assert len(response["inventory"]) == 100000
                    if len(seen) == 2:
                        break
            print(name, proc.pid, sorted(seen), "HTTP 200", flush=True)


if __name__ == "__main__":
    smoke()

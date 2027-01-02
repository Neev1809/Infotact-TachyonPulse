"""Run only against the seven local test apps we start."""
import sys
import time
from datetime import datetime
from pathlib import Path

import psutil

from scripts.check_targets import TARGETS, command, service, stop
from scripts.day20 import log, run, target_pid
from tachyonpulse.sampler.attach import build_attach_command, is_admin

PY = sys.executable


def trial(folder, name, port):
    realistic = port in TARGETS
    cmd = command(name) if realistic else [PY, f"simulator/{name}.py"]
    routes = {8000: ["/ok", "/block"], 8001: ["/report", "/fast-a"]}.get(port, ["/work", "/health"])
    with service(cmd, port) as (proc, url):
        pid = target_pid(proc, url) if realistic else next(
            p.pid for p in [proc, *proc.children(recursive=True)]
            if any(c.laddr.port == port and c.status == "LISTEN" for c in p.net_connections("tcp")))
        with (folder / f"{name}.log").open("wb") as stream:
            load = psutil.Popen([PY, "simulator/load.py", "--base-url", url, "--duration", "45",
                                 "--concurrency", "4", "--routes", *routes], stdout=stream, stderr=stream)
            try:
                time.sleep(2)
                for kind, flags in [("loop", ["--collapsed"]), ("tasks", ["--async-aware", "--collapsed"]),
                                    ("ordered", ["--gecko"])]:
                    if kind == "ordered" and port != 8001:
                        continue
                    if load.poll() is not None:
                        raise RuntimeError("Traffic ended early")
                    path = folder / (name + "-" + kind + (".json" if kind == "ordered" else ".txt"))
                    if not run(folder, build_attach_command(pid, 5, path, flags)):
                        continue
                    analyze = [PY, "-m", "tachyonpulse", "blockers", "--input", str(path)]
                    if kind == "ordered":
                        for threshold in ("20ms", "100ms"):
                            run(folder, [*analyze, "--profile-only", "--blocker-threshold", threshold])
                    else:
                        run(folder, analyze + (["--profile-only"] if port == 8001 else []))
            finally:
                stop(load)


def main():
    if not is_admin():
        raise SystemExit("Run in Administrator PowerShell")
    folder = Path("snapshots") / datetime.now().strftime("day21-%Y%m%d-%H%M%S")
    folder.mkdir()
    log(folder, str(folder))
    for port, name in {8000: "target_app", 8001: "mystery_app", **TARGETS}.items():
        try:
            trial(folder, name, port)
        except (OSError, RuntimeError, psutil.Error) as error:
            log(folder, str(error))
    log(folder, "Finished. Check trial.log for individual results.")


if __name__ == "__main__":
    main()

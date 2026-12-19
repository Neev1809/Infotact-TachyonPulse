"""Draft throughput comparison against a running local target.

Workers alternate /ok and /health only. Each pair reverses the order of
baseline and profiling to reduce order bias. Run from the project root.
"""

import argparse
import asyncio
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

import httpx
import psutil


async def measure(client, seconds, concurrency):
    start = time.perf_counter()
    deadline = start + seconds

    async def worker(index):
        completed = 0
        while time.perf_counter() < deadline:
            route = ("/ok", "/health")[(index + completed) % 2]
            response = await client.get(route)
            response.raise_for_status()
            completed += 1
        return completed

    counts = await asyncio.gather(*(worker(i) for i in range(concurrency)))
    return sum(counts) / (time.perf_counter() - start)


async def profiled(client, args):
    # Allow time for interpreter startup and shutdown outside the timed window.
    with tempfile.TemporaryDirectory() as folder:
        output = Path(folder) / "profile.pstats"
        command = [sys.executable, "-m", "tachyonpulse", "attach", "--pid", str(args.pid),
                   "--duration", str(args.seconds + 2), "--out", str(output)]
        with subprocess.Popen(command) as proc:
            await asyncio.sleep(1)
            if proc.poll() is not None:
                raise RuntimeError("Attach exited before measurement.")
            rate = await measure(client, args.seconds, args.concurrency)
            if proc.poll() is not None:
                raise RuntimeError("Attach exited during measurement.")
            if proc.wait(timeout=30) or not output.is_file() or not output.stat().st_size:
                raise RuntimeError("Profiler failed or returned no profile.")
            return rate


def summarize(rounds):
    summary = {}
    for mode in ("baseline", "profiled"):
        rates = [pair[mode] for pair in rounds]
        summary[mode] = {"mean_rps": statistics.mean(rates),
                         "stdev_rps": statistics.stdev(rates) if len(rates) > 1 else None}
    baseline = summary["baseline"]["mean_rps"]
    summary["degradation_pct"] = 100 * (baseline - summary["profiled"]["mean_rps"]) / baseline
    return summary


async def benchmark(args):
    target = psutil.Process(args.pid)
    if not any(c.status == psutil.CONN_LISTEN and c.laddr.port == 8000
               and c.laddr.ip == "127.0.0.1" for c in target.net_connections(kind="tcp")):
        raise RuntimeError("PID must own the target listener on 127.0.0.1:8000.")
    rounds = []
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", trust_env=False) as client:
        print("Warming up for 10 seconds...", flush=True)
        await measure(client, 10, args.concurrency)
        for i in range(args.rounds):
            pair = {}
            modes = ("baseline", "profiled")
            for mode in (modes if i % 2 == 0 else reversed(modes)):
                if not target.is_running():
                    raise RuntimeError("Target exited.")
                pair[mode] = (await profiled(client, args) if mode == "profiled"
                              else await measure(client, args.seconds, args.concurrency))
                print(f"Round {i+1} {mode}: {pair[mode]:.2f} requests/s", flush=True)
            rounds.append(pair)
    return {**vars(args), "warmup_seconds": 10, "routes": ["/ok", "/health"],
            "rounds_rps": rounds, "summary": summarize(rounds)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", required=True, type=int)
    parser.add_argument("--seconds", type=int, default=30)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--smoke", action="store_true", help="Label results as a functionality check")
    args = parser.parse_args()
    if min(args.seconds, args.rounds, args.concurrency, args.pid) < 1:
        parser.error("All numeric arguments must be positive.")
    try:
        result = asyncio.run(benchmark(args))
        path = Path("evidence/overhead-results.json")
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print("Smoke check" if args.smoke else "Draft benchmark", path)
        print(json.dumps(result["summary"], indent=2))
    except (OSError, RuntimeError, psutil.Error, httpx.HTTPError, subprocess.SubprocessError) as exc:
        sys.exit(f"Benchmark failed: {exc}")


if __name__ == "__main__":
    main()

"""Compare throughput against a running local target with A/B and A/A pairs.

Workers alternate /ok and /health only. Each pair reverses the order of
baseline and profiling to reduce order bias. Run from the project root.
"""

import argparse
import asyncio
import json
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
import psutil


async def measure(client, seconds, concurrency):
    process = psutil.Process()
    process.cpu_percent()
    start = time.perf_counter()
    deadline = start + seconds

    async def worker(index):
        completed = 0
        longest = 0.0
        while time.perf_counter() < deadline:
            route = ("/ok", "/health")[(index + completed) % 2]
            sent = time.perf_counter()
            response = await client.get(route)
            longest = max(longest, (time.perf_counter() - sent) * 1000)
            response.raise_for_status()
            completed += 1
        return completed, longest

    results = await asyncio.gather(*(worker(i) for i in range(concurrency)))
    counts, maxima = zip(*results)
    elapsed = time.perf_counter() - start
    return {"rps": sum(counts) / elapsed, "requests": sum(counts), "elapsed": elapsed,
                "max_latency_ms": max(maxima), "client_cpu_pct": process.cpu_percent()}


async def profiled(client, args):
    # Allow time for interpreter startup and shutdown outside the timed window.
    with tempfile.TemporaryDirectory() as folder:
        output = Path(folder) / "profile.pstats"
        command = [sys.executable, "-m", "tachyonpulse", "attach", "--pid", str(args.pid),
                   "--duration", str(args.seconds + 2), "--out", str(output)]
        if args.sampling_rate:
            command.extend(["--sampling-rate", args.sampling_rate])
        with subprocess.Popen(command) as proc:  # noqa: ASYNC220 - launch before timing starts
            await asyncio.sleep(1)
            if proc.poll() is not None:
                raise RuntimeError("Attach exited before measurement.")
            rate = await measure(client, args.seconds, args.concurrency)
            if proc.poll() is not None:
                raise RuntimeError("Attach exited during measurement.")
            if proc.wait(timeout=30) or not output.is_file() or not output.stat().st_size:
                raise RuntimeError("Profiler failed or returned no profile.")
            return rate


def summarize(rounds, modes):
    summary = {}
    for mode in modes:
        rates = [pair[mode]["rps"] for pair in rounds]
        summary[mode] = {"mean_rps": statistics.mean(rates),
                         "stdev_rps": statistics.stdev(rates) if len(rates) > 1 else None}
    baseline = summary[modes[0]]["mean_rps"]
    summary["difference_pct"] = 100 * (baseline - summary[modes[1]]["mean_rps"]) / baseline
    return summary


def interpret(degradation, noise):
    if degradation >= 2:
        return "Measured degradation is at least 2%. Compare a lower sampling rate."
    if noise >= 2:
        return "A/A noise is at least 2%. This run cannot establish the target."
    if abs(degradation) <= noise:
        return "The measured change is indistinguishable from A/A noise."
    if degradation < 0:
        return "Profiled throughput was higher. This does not establish a speedup."
    return "Measured degradation is under 2% and exceeds the observed A/A difference."


async def benchmark(args):
    target = psutil.Process(args.pid)
    if not any(c.status == psutil.CONN_LISTEN and c.laddr.port == 8000
               and c.laddr.ip == "127.0.0.1" for c in target.net_connections(kind="tcp")):
        raise RuntimeError("PID must own the target listener on 127.0.0.1:8000.")
    result = {**vars(args), "warmup_seconds": 10, "routes": ["/ok", "/health"],
              "ab": [], "aa": [], "summary": {}}
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", trust_env=False) as client:
        print("Warming up for 10 seconds...", flush=True)
        await measure(client, 10, args.concurrency)
        for kind, count, modes in (("ab", args.rounds, ("baseline", "profiled")),
                                   ("aa", args.controls, ("control1", "control2"))):
            for i in range(count):
                pair = {}
                result[kind].append(pair)
                for mode in (modes if i % 2 == 0 else reversed(modes)):
                    if not target.is_running():
                        raise RuntimeError("Target exited.")
                    row = (await profiled(client, args) if mode == "profiled"
                           else await measure(client, args.seconds, args.concurrency))
                    pair[mode] = row
                    print(f"Round {i+1} {mode}: {row['rps']:.3f} requests/s, "
                          f"client CPU {row['client_cpu_pct']}%", flush=True)
                    if args.output:
                        Path(args.output).write_text(json.dumps(result, indent=2), encoding="utf-8")
            result["summary"][kind] = summarize(result[kind], modes)
    summary = result["summary"]
    summary["noise_pct"] = abs(summary["aa"]["difference_pct"])
    summary["interpretation"] = interpret(summary["ab"]["difference_pct"], summary["noise_pct"])
    summary["peak_client_cpu_pct"] = max(row["client_cpu_pct"] for pair in result["ab"] + result["aa"]
                                         for row in pair.values())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", required=True, type=int)
    parser.add_argument("--seconds", type=int, default=30)
    parser.add_argument("--rounds", type=int, default=6)
    parser.add_argument("--controls", type=int, default=4)
    parser.add_argument("--sampling-rate", choices=["250hz"])
    parser.add_argument("--output")
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--smoke", action="store_true", help="Label results as a functionality check")
    args = parser.parse_args()
    if args.smoke:
        args.seconds, args.rounds, args.controls = 10, 2, 2
    if min(args.seconds, args.rounds, args.controls, args.concurrency, args.pid) < 1:
        parser.error("All numeric arguments must be positive.")
    try:
        suffix = "smoke" if args.smoke else "250hz" if args.sampling_rate else "results"
        args.output = args.output or f"evidence/overhead-{suffix}.json"
        path = Path(args.output)
        path.parent.mkdir(exist_ok=True)
        if path.exists():
            sys.exit(f"Preserve {path} and choose a new --output before repeating.")
        result = asyncio.run(benchmark(args))
        path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print("Smoke check only" if args.smoke else "Audit", path)
        print(json.dumps(result["summary"], indent=2))
    except (OSError, RuntimeError, psutil.Error, httpx.HTTPError, subprocess.SubprocessError) as exc:
        sys.exit(f"Benchmark failed: {exc}")


if __name__ == "__main__":
    main()

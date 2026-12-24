"""Measure real WebSocket snapshot gaps or run the informal Day 13 comparison."""
import argparse
import asyncio
import itertools
import json
import statistics
from datetime import datetime
from pathlib import Path

import httpx
import psutil
from websockets.asyncio.client import connect

from benchmarks.overhead import measure, summarize


async def watch(pid, seconds, ready=None):
    rows = []
    async with connect(f"ws://127.0.0.1:8100/ws/live?pid={pid}",
                       origin="http://localhost:5173", proxy=None, max_size=32 << 20) as ws:
        while True:
            msg = json.loads(await asyncio.wait_for(ws.recv(), 20))
            if msg["type"] == "status":
                continue
            if msg["type"] != "snapshot":
                raise RuntimeError(msg["message"])
            if (msg["window_seconds"], msg["rolling"]["seconds"]) != (2, 30):
                raise RuntimeError("Expected the default 2 s and 30 s settings.")
            rows.append({"seq": msg["seq"], "timestamp": msg["timestamp"], "samples": msg["total_samples"],
                             "rejected_rows": msg.get("rejected_rows"),
                             "block": any(b["leaf_function"] == "time.sleep" and
                                       "target_app.py:block:40" in b["stack"]
                                       for b in msg["window"]["blockers"])})
            if ready:
                ready.set()
            times = [datetime.fromisoformat(row["timestamp"]) for row in rows]
            if (times[-1] - times[0]).total_seconds() >= seconds:
                break
    gaps = [(b - a).total_seconds() for a, b in itertools.pairwise(times)]
    return {"rows": rows, "gaps": gaps, "mean": statistics.mean(gaps), "minimum": min(gaps), "maximum": max(gaps)}


async def connected(client, pid):
    ready = asyncio.Event()
    async with asyncio.TaskGroup() as group:
        stream = group.create_task(watch(pid, 30, ready))
        await ready.wait()
        result = await measure(client, 30, 10)
    result["stream"] = stream.result()
    # Let the server reap its last child before the next arm.
    await asyncio.sleep(1)
    return result


async def run(pid, mode):
    target = psutil.Process(pid)
    if not any(c.status == psutil.CONN_LISTEN and c.laddr == ("127.0.0.1", 8000)
               for c in target.net_connections(kind="tcp")):
        raise RuntimeError("Use the PID listening on 127.0.0.1:8000.")
    path = Path(f"evidence/live-{mode}.json")
    if path.exists():
        raise FileExistsError(path)
    data = {"pid": pid, "interval": 2, "rolling": 30}
    if mode == "timing":
        data.update(await watch(pid, 60))
        print(data["mean"], data["minimum"], data["maximum"])
    else:
        data.update(warmup=10, seconds=30, concurrency=10, routes=["/ok", "/health"], pairs=[])
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", trust_env=False) as client:
            await measure(client, 10, 10)
            modes = ("baseline", "live")
            for i in range(3):
                pair = {}
                data["pairs"].append(pair)
                for arm in (reversed(modes) if i % 2 else modes):
                    if not target.is_running():
                        raise RuntimeError("Target exited.")
                    pair[arm] = (await connected(client, pid) if arm == "live"
                                 else await measure(client, 30, 10))
                    print(i + 1, arm, pair[arm]["rps"], flush=True)
                    path.write_text(json.dumps(data, indent=2))
        data["summary"] = summarize(data["pairs"], modes)
        print(data["summary"])
    path.write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pid", type=int)
    parser.add_argument("mode", choices=["timing", "overhead"])
    args = parser.parse_args()
    asyncio.run(run(args.pid, args.mode))

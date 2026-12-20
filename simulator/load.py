"""Generate steady, weighted traffic for the chaotic profiling target."""

from __future__ import annotations

import argparse
import asyncio
import random
import time
from collections import Counter, defaultdict
from collections.abc import Sequence

import httpx


ROUTES: tuple[tuple[str, int], ...] = (
    ("/ok", 40),
    ("/block", 20),
    ("/slow-json", 10),
    ("/cpu", 10),
    ("/thread-work", 10),
    ("/health", 5),
    ("/leak", 5),
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command-line options for the load generator."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--routes", nargs="+", help="Space-separated paths, equally weighted")
    parser.add_argument("--duration", type=float, default=30, help="Run time in seconds")
    parser.add_argument("--concurrency", type=int, default=10, help="Number of workers")
    args = parser.parse_args(argv)
    if args.routes and any(not path.startswith("/") for path in args.routes):
        parser.error("Each route must start with /")
    if args.duration <= 0:
        parser.error("--duration must be greater than zero")
    if args.concurrency <= 0:
        parser.error("--concurrency must be greater than zero")
    return args


def percentile(values: list[float], percentage: float) -> float:
    """Return a linearly interpolated percentile from latency values in ms."""
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentage
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


async def worker(
    client: httpx.AsyncClient,
    base_url: str,
    deadline: float,
    latencies: dict[str, list[float]],
    statuses: Counter[str],
    errors: Counter[str],
    routes=ROUTES,
) -> None:
    """Issue weighted requests until the shared deadline passes."""
    paths, weights = zip(*routes)
    while time.perf_counter() < deadline:
        path = random.choices(paths, weights=weights, k=1)[0]
        started = time.perf_counter()
        try:
            response = await client.get(f"{base_url.rstrip('/')}{path}")
        except httpx.RequestError as exc:
            errors[type(exc).__name__] += 1
            continue
        latency_ms = (time.perf_counter() - started) * 1_000
        latencies[path].append(latency_ms)
        statuses[f"{path} {response.status_code}"] += 1


def print_summary(
    elapsed: float,
    latencies: dict[str, list[float]],
    statuses: Counter[str],
    errors: Counter[str],
    routes=ROUTES,
) -> None:
    """Print overall counts and per-route latency percentiles."""
    total = sum(len(values) for values in latencies.values()) + sum(errors.values())
    print("\nLoad summary")
    print(f"Total requests: {total}")
    print(f"Requests/second: {total / elapsed:.2f}")
    print(f"Request errors: {sum(errors.values())}")
    if statuses:
        print("Status counts: " + ", ".join(f"{key}={value}" for key, value in sorted(statuses.items())))
    if errors:
        print("Error types: " + ", ".join(f"{key}={value}" for key, value in sorted(errors.items())))
    print("Latency by route (ms):")
    for path, _ in routes:
        values = latencies[path]
        if not values:
            print(f"  {path:12} no completed requests")
            continue
        print(
            f"  {path:12} p50={percentile(values, 0.50):7.2f} "
            f"p95={percentile(values, 0.95):7.2f} p99={percentile(values, 0.99):7.2f}"
        )


async def main(argv: Sequence[str] | None = None) -> None:
    """Run the configured workers and report their request statistics."""
    args = parse_args(argv)
    routes = [(path, 1) for path in args.routes] if args.routes else ROUTES
    latencies: dict[str, list[float]] = defaultdict(list)
    statuses: Counter[str] = Counter()
    errors: Counter[str] = Counter()
    started = time.perf_counter()
    deadline = started + args.duration
    timeout = httpx.Timeout(10.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        await asyncio.gather(
            *(worker(client, args.base_url, deadline, latencies, statuses, errors, routes)
              for _ in range(args.concurrency))
        )
    print_summary(time.perf_counter() - started, latencies, statuses, errors, routes)


if __name__ == "__main__":
    asyncio.run(main())

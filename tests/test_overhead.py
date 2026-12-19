"""Check benchmark logic without attaching or publishing simulated numbers."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from benchmarks import overhead


def test_paired_measurements(monkeypatch):
    listener = SimpleNamespace(status="LISTEN", laddr=SimpleNamespace(port=8000, ip="127.0.0.1"))
    process = Mock()
    process.net_connections.return_value = [listener]
    monkeypatch.setattr(overhead.psutil, "Process", lambda pid: process)
    order = []

    async def baseline(client, seconds, concurrency):
        order.append(("baseline", seconds, concurrency))
        return 100

    async def profile(client, args):
        order.append(("profiled", args.seconds, args.concurrency))
        return 98

    monkeypatch.setattr(overhead, "measure", baseline)
    monkeypatch.setattr(overhead, "profiled", profile)
    result = asyncio.run(overhead.benchmark(SimpleNamespace(
        pid=123, rounds=2, seconds=3, concurrency=4, smoke=True)))
    assert order == [("baseline", 10, 4), ("baseline", 3, 4), ("profiled", 3, 4),
                     ("profiled", 3, 4), ("baseline", 3, 4)]
    assert result["summary"]["degradation_pct"] == pytest.approx(2)
    assert result["summary"]["profiled"]["stdev_rps"] == 0


def test_only_light_routes(monkeypatch):
    client = Mock()
    client.get = AsyncMock(return_value=Mock())
    clock = iter([0, 0.1, 0.2, 1, 1])
    monkeypatch.setattr(overhead, "time", SimpleNamespace(perf_counter=lambda: next(clock)))
    assert asyncio.run(overhead.measure(client, 1, 1)) == 2
    assert [call.args[0] for call in client.get.await_args_list] == ["/ok", "/health"]

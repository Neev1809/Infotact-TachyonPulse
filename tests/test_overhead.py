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
        return {"rps": 100, "client_cpu_pct": 70}

    async def profile(client, args):
        order.append(("profiled", args.seconds, args.concurrency))
        return {"rps": 98, "client_cpu_pct": 91}

    monkeypatch.setattr(overhead, "measure", baseline)
    monkeypatch.setattr(overhead, "profiled", profile)
    result = asyncio.run(overhead.benchmark(SimpleNamespace(
        pid=123, rounds=2, controls=2, seconds=3, concurrency=4, smoke=True, output=None)))
    assert order == [("baseline", 10, 4), ("baseline", 3, 4), ("profiled", 3, 4),
                     ("profiled", 3, 4), ("baseline", 3, 4)] + [("baseline", 3, 4)] * 4
    assert [list(pair) for pair in result["aa"]] == [["control1", "control2"], ["control2", "control1"]]
    assert result["summary"]["ab"]["difference_pct"] == pytest.approx(2)
    assert result["summary"]["ab"]["profiled"]["stdev_rps"] == 0
    assert result["summary"]["noise_pct"] == 0
    assert result["summary"]["peak_client_cpu_pct"] == 91


def test_only_light_routes(monkeypatch):
    client = Mock()
    client.get = AsyncMock(return_value=Mock())
    clock = iter([0, 0.1, 0.11, 0.15, 0.2, 0.21, 0.31, 1, 1])
    monkeypatch.setattr(overhead, "time", SimpleNamespace(perf_counter=lambda: next(clock)))
    result = asyncio.run(overhead.measure(client, 1, 1))
    assert result["rps"] == 2
    assert result["max_latency_ms"] == pytest.approx(100)
    assert [call.args[0] for call in client.get.await_args_list] == ["/ok", "/health"]


def test_noise_and_threshold():
    assert "cannot establish" in overhead.interpret(1, 2)
    assert "indistinguishable" in overhead.interpret(1, 1.5)
    assert "under 2%" in overhead.interpret(1.5, 0.2)
    assert "lower sampling rate" in overhead.interpret(2, 0.1)

import asyncio
import json
from unittest.mock import AsyncMock

import httpx
import pytest

from tachyonpulse.watchdog import Watchdog, validate_url


def exercise(folder, events, *, running=True, capture=None, **options):
    clock = [0]
    capture = capture or AsyncMock(return_value=(0, "trace"))
    monitor = Watchdog(123, "http://localhost/health", folder, alive=lambda: running,
                       capture=capture, clock=lambda: clock[0], **options)
    def handle(request):
        if status == 0:
            raise httpx.ReadTimeout("timeout")
        if status == -1:
            raise httpx.ConnectError("Connection refused")
        return httpx.Response(status)
    async def run():
        nonlocal status
        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            for status in events:
                clock[0] += 2
                if not await monitor.check(client):
                    break
    status = None
    asyncio.run(run())
    return monitor, [json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))]


@pytest.mark.parametrize("events", [[200]*6, [0, 200, 503, 200]])
def test_no_incident(tmp_path, events):
    assert not exercise(tmp_path, events)[1]


def test_timeout_pair(tmp_path):
    monitor, rows = exercise(tmp_path, [200]*12 + [0]*8)
    row, = rows
    assert row["failure_type"] == "timeout" and row["failure_count"] == 2
    assert len(row["response_ms"]) == 10 and row["pid"] == 123
    assert row["health_url"] == monitor.url and row["timestamp"] and row["python_version"]
    assert row["dump_exit_code"] == 0 and len(row["commands"]) == 2
    assert next(tmp_path.glob("*.txt")).read_text().count("trace") == 2


def test_recovery_and_gap(tmp_path):
    events = [503, 503, 200, 0, 0]
    assert len(exercise(tmp_path / "gap", events)[1]) == 1
    assert len(exercise(tmp_path / "recover", events, min_gap=0)[1]) == 2


def test_wsgi_thread_view_is_preserved_when_asyncio_unavailable(tmp_path):
    error = "RuntimeError: AsyncioDebug section not available"
    capture = AsyncMock(side_effect=[(0, "delivery stack"), (1, error)])
    _, rows = exercise(tmp_path, [0, 0], capture=capture)
    assert rows[0]["status"] == "partial: threads saved, asyncio unavailable"
    assert rows[0]["exit_codes"] == [0, 1]
    text = next(tmp_path.glob("*.txt")).read_text()
    assert "delivery stack" in text and error in text


def test_exit(tmp_path):
    capture = AsyncMock()
    _, rows = exercise(tmp_path, [-1], running=False, capture=capture)
    assert rows[0]["status"] == "process exited"
    assert rows[0]["failure_type"] == "connection refused"
    assert not list(tmp_path.glob("*.txt"))
    capture.assert_not_awaited()


def test_retention(tmp_path):
    (tmp_path / "notes.txt").write_text("keep")
    _, rows = exercise(tmp_path, [500, 200, 501, 200, 502], failures=1, retention=2, min_gap=0)
    assert [r["failure_type"] for r in rows] == ["HTTP 501", "HTTP 502"]
    assert len(list(tmp_path.glob("hung-*.txt"))) == 2
    assert (tmp_path / "notes.txt").exists()


def test_slow(tmp_path):
    async def delayed(command):
        await asyncio.sleep(5)
    monitor, rows = exercise(tmp_path, [0, 0, 200], capture=delayed, dump_timeout=0.01)
    assert "timed out" in rows[0]["status"] and monitor.armed and monitor.checks == 3


@pytest.mark.parametrize("url", ["https://localhost.example", "file:///tmp", "http://localhost@remote"])
def test_local_only(url):
    with pytest.raises(ValueError):
        validate_url(url)
    validate_url("http://[::1]:9000")
    validate_url("https://example.org", True)

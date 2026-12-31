import asyncio
import os
import sys
from datetime import datetime

import psutil
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from tachyonpulse.server import live
from tachyonpulse.server.app import app

ORIGIN = {"origin": "http://localhost:8100"}


def test_live_window_validation(tmp_path):
    path = tmp_path / "window.txt"
    path.write_bytes(b"bad\nloop;work 7\nframe 0\nbad\xff 1\n")
    assert live.live_rows(path) == (["loop;work 7"], 3)
    path.write_text("bad")
    with pytest.raises(ValueError, match="no valid folded"):
        live.live_rows(path)


class Fake:
    def __init__(self, pid):
        self.count = self.busy = self.peak = 0

    async def __call__(self, seconds):
        self.busy += 1
        self.peak = max(self.peak, self.busy)
        try:
            await asyncio.sleep(0.025)
            self.count += 1
            return [f"loop._run_once;time.sleep {self.count}"]
        finally:
            self.busy -= 1


@pytest.fixture
def client(monkeypatch):
    from starlette.datastructures import State
    monkeypatch.setattr(app, "state", State({"sessions": live.Sessions(Fake, 0.02, 0.2),
                                                "origins": list(app.state.origins), "allow_missing_origin": False}))
    with TestClient(app) as api:
        yield api


def connect(client, pid=123):
    return client.websocket_connect(f"/ws/live?pid={pid}", headers=ORIGIN)


def snapshot(ws):
    message = ws.receive_json()
    while message["type"] == "status":
        message = ws.receive_json()
    return message


def test_shared_session(client):
    sessions = app.state.sessions
    with connect(client) as first:
        one = snapshot(first)
        session = sessions.active[123]
        with connect(client) as second:
            assert len(session.clients) == 2
            two = snapshot(second)
            assert sessions.active[123] is session
            assert two["type"] == "snapshot"
            assert two["seq"] > one["seq"]
            assert datetime.fromisoformat(two["timestamp"]).tzinfo
            assert two["window"]["tree"]["value"] == two["total_samples"] == two["seq"]
            assert two["window"]["blockers"][0]["leaf_function"] == "time.sleep"
            assert two["rolling"]["tree"]["value"] == sum(range(1, two["seq"] + 1))
        assert len(session.clients) == 1
        assert snapshot(first)["seq"] > one["seq"]
    assert not sessions.active
    assert session.task.done() and session.sample.busy == 0 and session.sample.peak == 1


@pytest.mark.parametrize("pid", ["", "-1", "0", "a", "1.2", "4294967296", "1&pid=2", os.getpid()])
def test_invalid(client, pid):
    with pytest.raises(WebSocketDisconnect) as exc, connect(client, pid) as ws:
        ws.receive_json()
    assert exc.value.code == 1008
    assert not app.state.sessions.active


@pytest.mark.parametrize("headers", [{}, {"origin": "http://localhost:5173.example.com"}])
def test_origin(client, headers):
    with pytest.raises(WebSocketDisconnect), client.websocket_connect("/ws/live?pid=1", headers=headers):
        pytest.fail("Unexpected accept")


def test_exit(client):
    async def gone(seconds):
        raise ProcessLookupError
    app.state.sessions.factory = lambda pid: gone
    with connect(client) as ws:
        assert snapshot(ws)["type"] == "ended"


def test_admin_warning(client, monkeypatch):
    monkeypatch.setattr(live, "is_admin", lambda: False)
    app.state.sessions.factory = live.Profiler
    with connect(client, os.getppid()) as ws:
        result = snapshot(ws)
        assert result["type"] == "error" and "Administrator" in result["message"]


def test_attach_failure_and_origin_opt_in(client):
    async def broken(seconds):
        raise RuntimeError("Profiler could not read target.")
    app.state.sessions.factory = lambda pid: broken
    app.state.allow_missing_origin = True
    with client.websocket_connect("/ws/live?pid=123") as ws:
        assert snapshot(ws) == {"type": "error", "message": "Profiler could not read target."}
    with pytest.raises(WebSocketDisconnect), client.websocket_connect(
            "/ws/live?pid=123", headers={"origin": "null"}):
        pytest.fail("Missing-origin opt-in must not allow an explicit null origin.")


def test_caps(client):
    app.state.sessions.limit = app.state.sessions.clients = 1
    with connect(client) as first:
        for pid in [123, 456]:
            with pytest.raises(WebSocketDisconnect), connect(client, pid) as ws:
                ws.receive_json()
        assert snapshot(first)["type"] == "snapshot"


def test_processes(client):
    rows = client.get("/api/processes").json()
    assert all(row["pid"] != os.getpid() and len(row["command"]) <= 80 for row in rows)


def test_drop_and_expiry():
    async def check():
        session = live.LiveSession(123, Fake(123), 0.01, 0.02)
        queue = session.subscribe()
        try:
            while session.sample.count < 3:
                await asyncio.sleep(0.005)
            assert queue.qsize() == 1
            latest = queue.get_nowait()
            assert latest["rolling"]["tree"]["value"] == latest["seq"]
        finally:
            session.task.cancel()
            await asyncio.gather(session.task, return_exceptions=True)
    asyncio.run(asyncio.wait_for(check(), 3))


@pytest.mark.live_process
def test_disconnect_reaps_real_child(client, monkeypatch, tmp_path):
    marker = tmp_path / "pid"
    def command(*args):
        return [sys.executable, "-c", ("import os,time,pathlib; "
                f"pathlib.Path({str(marker)!r}).write_text(str(os.getpid())); time.sleep(15)")]
    monkeypatch.setattr(live, "build_attach_command", command)
    monkeypatch.setattr(live, "is_admin", lambda: True)
    app.state.sessions.factory = live.Profiler
    import time
    with connect(client, os.getppid()) as ws:
        assert ws.receive_json()["type"] == "status"
        for _ in range(150):
            if marker.exists() and marker.stat().st_size:
                break
            time.sleep(0.02)
        child = psutil.Process(int(marker.read_text()))
    # Windows can still be finalizing the venv launcher's child on disconnect.
    # Require exit well before the test child's 15-second natural lifetime.
    child.wait(timeout=3)
    assert not child.is_running()

import asyncio

from fastapi.testclient import TestClient

from tachyonpulse.server import app as server
from tachyonpulse.server.live import LiveSession


def test_body_and_saved_file_bounds(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "EVIDENCE", tmp_path)
    client = TestClient(server.app)
    assert client.post("/api/report", content=iter([b"a"*3000000, b"b"*2000000]),
                       headers={"Content-Type": "application/json"}).status_code == 413
    assert client.get("/api/files", headers={"host": "unrelated.invalid"}).status_code == 400
    (tmp_path / "busy").write_text("a;"*201 + "leaf 1")
    assert client.get("/api/flamegraph?file=busy").status_code == 413
    (tmp_path / "big").write_bytes(b"x"*4000001)
    assert client.get("/api/blockers?file=big").status_code == 413


def test_hide_sampler_path():
    async def broken(seconds):
        raise PermissionError("private/path/target")

    async def check():
        session = LiveSession(1, broken)
        queue = session.subscribe()
        message = await queue.get()
        assert message["type"] == "error" and "private" not in message["message"]
        await session.task

    asyncio.run(check())

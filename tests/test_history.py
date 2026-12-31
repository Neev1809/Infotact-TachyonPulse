import asyncio
import os
from dataclasses import asdict
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from tachyonpulse.cli import main
from tachyonpulse.diff.engine import diff_profiles
from tachyonpulse.history import History
from tachyonpulse.server.app import app
from tachyonpulse.server.live import LiveSession

SID = "a" * 32


@pytest.fixture
def archive(tmp_path):
    store = History(tmp_path / "profiles.db")
    start = datetime.now(UTC) - timedelta(hours=1)
    for offset, rows in [(0, ["main;a 1", "main;a 2"]), (2, ["main;a 3", "main;b 4"])]:
        store.record(SID, os.getpid(), start+timedelta(seconds=offset), 2, rows)
    return store, start


def test_range_and_retention(archive, monkeypatch, capsys):
    store, t = archive
    assert store.profile(SID, t, t+timedelta(seconds=2)) == ["main;a 3"]
    assert store.profile(SID, t, t+timedelta(seconds=4)) == ["main;a 6", "main;b 4"]
    store.record("b"*32, os.getpid(), t-timedelta(days=8), 1, ["old 1"])
    assert [s["id"] for s in store.sessions()] == [SID]
    monkeypatch.setenv("TACHYON_HISTORY_DB", str(store.path))
    assert main(["history", "list"]) == 0 and SID in capsys.readouterr().out
    assert main(["history", "prune", "--days", "1"]) == 0
    with pytest.raises(LookupError):
        store.profile("1; DROP TABLE windows", t, t+timedelta(seconds=4))
    assert store.sessions()


def test_size_cap(tmp_path):
    store = History(tmp_path / "limited.db", cap=65536)
    t = datetime.now(UTC)
    for i in range(12):
        store.record(SID, os.getpid(), t+timedelta(seconds=i), 1, [str(i)+"x"*8000+" 1"])
    assert store.path.stat().st_size <= store.cap
    rows = store.profile(SID, t, t+timedelta(minutes=1))
    assert any(r.startswith("11x") for r in rows)
    assert not any(r.startswith("0x") for r in rows)


def test_history_api(archive, monkeypatch):
    store, t = archive
    monkeypatch.setattr(app.state.sessions, "history", store)
    client = TestClient(app)
    assert client.get("/api/history/sessions").json()[0]["id"] == SID
    a, b, c = [(t+timedelta(seconds=n)).isoformat() for n in (0, 2, 4)]
    params = {"session": SID, "from": a, "to": b}
    url = "/api/history/profile"
    assert client.get(url, params=params).json()["tree"]["value"] == 3
    for bad in [{"session": "1; DROP TABLE windows"}, {"from": b}, {"to": "bad"},
                {"to": (t+timedelta(days=2)).isoformat()}, {"from": "2026-01-01T00:00"},
                {"extra": "1"}]:
        assert client.get(url, params=params | bad).status_code == 422
    params.update(other_session=SID, other_from=b, other_to=c)
    result = client.get("/api/history/compare", params=params)
    assert result.json() == asdict(diff_profiles(["main;a 3"], ["main;a 3", "main;b 4"]))


def test_failed_archive_does_not_interrupt_live(caplog):
    class Broken:
        def record(self, *args):
            raise OSError("full")

    async def sample(seconds):
        return ["loop;work 2"]

    async def check():
        session = LiveSession(123, sample, interval=.02, history=Broken())
        queue = session.subscribe()
        try:
            for _ in range(3):
                assert (await asyncio.wait_for(queue.get(), 2))["type"] == "snapshot"
        finally:
            session.task.cancel()
            await asyncio.gather(session.task, return_exceptions=True)

    asyncio.run(check())
    assert "History write failed" in caplog.text

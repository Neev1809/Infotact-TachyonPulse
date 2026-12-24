import json

import pytest
from fastapi.testclient import TestClient

from tachyonpulse.server import app as server


def test_snapshot_browser(client, tmp_path, monkeypatch):
    monkeypatch.setattr(server, "SNAPSHOTS", tmp_path)
    for pid, day in [(321, "01"), (111, "02")]:
        name = f"hung-{pid}-202612{day}T102030123456Z"
        meta = {"pid": pid, "failure_type": "timeout", "status": "saved", "timestamp": day}
        (tmp_path / (name + ".json")).write_text(json.dumps(meta))
        (tmp_path / (name + ".txt")).write_text("freeze")
    assert [r["pid"] for r in client.get("/api/snapshots").json()] == [111, 321]
    assert client.get("/api/snapshots/" + name).json() == {"metadata": meta, "text": "freeze"}
    assert client.get("/api/snapshots/hung-1-20261201T102030123456Z").status_code == 404
    assert client.get("/api/snapshots", headers={"Origin": "https://example.org"}).status_code == 403


@pytest.mark.parametrize("name", ["..%5Cconfig", "%2e%2e%2fconfig", "a.json", "hung-5-x", "test:ads"])
def test_snapshot_traversal(client, name):
    assert client.get("/api/snapshots/" + name).status_code in (400, 404)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "EVIDENCE", tmp_path)
    (tmp_path / "example.folded").write_text("loop._run_once;time.sleep 7\nidle 3")
    (tmp_path / "samples.txt").write_bytes(b"\xff\x00")
    (tmp_path / "load.txt").write_text("Load summary\nTotal requests: 3056")
    with TestClient(server.app) as api:
        yield api


def test_files_and_cors(client):
    response = client.get("/api/files", headers={"Origin": "http://localhost:5173"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert response.json() == ["example.folded"]


def test_report_download(client):
    for payload in [{"file": "example.folded"},
                    {"file": "example.folded", "compare": "example.folded"},
                    {"rows": ["worker;hello 2"], "pid": 123, "seconds": 2}]:
        response = client.post("/api/report", json=payload)
        assert response.status_code == 200
        assert "attachment" in response.headers["content-disposition"]
        assert "Flamegraph" in response.text
    for payload in [{"file": "../secret"}, {"file": "example.folded", "compare": "a/b"},
                    {"rows": ["invalid"], "pid": 1, "seconds": 2},
                    {"snapshot": "snapshots/raw.txt"}]:
        assert client.post("/api/report", json=payload).status_code in (400, 422)


def test_tree_and_blocker_share_denominator(client):
    params = {"file": "example.folded"}
    assert client.get("/api/flamegraph", params=params).json()["value"] == 10
    hit, = client.get("/api/blockers", params=params).json()
    assert hit["leaf_function"] == "time.sleep"
    assert hit["percent_of_total"] == 70


@pytest.mark.parametrize("endpoint", ["flamegraph", "blockers"])
@pytest.mark.parametrize("name", ["../secret", r"..\secret", "sub/file", "a..b", "C:private"])
def test_reject_paths(client, endpoint, name):
    assert client.get(f"/api/{endpoint}", params={"file": name}).status_code == 400


def test_missing_and_invalid(client):
    assert client.get("/api/flamegraph?file=missing").status_code == 404
    assert client.get("/api/blockers?file=samples.txt").status_code == 422


@pytest.mark.parametrize("name,status", [("../secret", 400), (r"sub\file", 400),
                                         ("missing", 404), ("samples.txt", 422)])
@pytest.mark.parametrize("side", ["before", "after"])
def test_diff_files(client, name, status, side):
    params = {"before": "example.folded", "after": "example.folded"}
    params[side] = name
    assert client.get("/api/diff", params=params).status_code == status


def test_diff_limits(client, tmp_path):
    (tmp_path / "b.txt").write_text("idle 9\ntime.sleep 1")
    url = "/api/diff?before=example.folded&after=b.txt"
    assert client.get(url).json()["regressions"] == []
    data = client.get(url + "&min_samples=10&threshold=5").json()
    assert data["regressions"][0]["name"] == "idle"
    assert data["tree"]["after"] == 10
    for option in ("min_samples=0", "threshold=101", "threshold=nan"):
        assert client.get(url + "&" + option).status_code == 422

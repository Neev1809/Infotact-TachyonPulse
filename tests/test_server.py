import pytest
from fastapi.testclient import TestClient

from tachyonpulse.server import app as server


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

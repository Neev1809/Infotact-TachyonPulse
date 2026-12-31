import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from tachyonpulse.server import app as server


def test_static_routes(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "DIST", tmp_path)
    with TestClient(server.app) as client:
        assert client.get("/").status_code == 503
        (tmp_path / "index.html").write_text('<div id="root"></div>')
        for url in ("/", "/history/reload"):
            response = client.get(url)
            assert response.status_code == 200 and 'id="root"' in response.text
        for url in ("/api/missing", "/assets/missing.js", "/ws/unknown"):
            assert client.get(url).status_code == 404
        for url in ("/..%2f..%2fsecret", "/%2e%2e%5csecret", "/C%3A/secret"):
            assert client.get(url).status_code == 400


def test_configured_origin(monkeypatch):
    monkeypatch.delenv("TACHYON_ORIGINS", raising=False)
    from starlette.datastructures import State
    monkeypatch.setattr(server.app, "state", State({"origins": server.origins(8500)}))
    with TestClient(server.app) as client:
        for host in ("localhost", "127.0.0.1"):
            with client.websocket_connect("/ws/live?pid=0", headers={"origin": f"http://{host}:8500"}) as ws:
                assert "PID" in ws.receive()["reason"]
        for origin in ("http://localhost:5173", "http://localhost:8100", "https://other.invalid"):
            with pytest.raises(WebSocketDisconnect), client.websocket_connect(
                "/ws/live?pid=0", headers={"origin": origin}
            ):
                pytest.fail("Origin accepted")


def test_open_configured_port(monkeypatch):
    from unittest.mock import patch

    from starlette.datastructures import State

    from tachyonpulse.cli import main
    from tachyonpulse.server.live import Sessions

    monkeypatch.setattr(server.app, "state", State({"origins": [], "sessions": Sessions()}))
    with patch("threading.Timer") as timer, patch("uvicorn.run") as run:
        assert main(["serve", "--port", "8210", "--open", "--history"]) == 0
        assert run.call_args.kwargs["host"] == "127.0.0.1"
        assert run.call_args.kwargs["port"] == 8210
        assert timer.call_args.kwargs["args"] == ("http://127.0.0.1:8210/",)
        timer.return_value.start.assert_called_once()
        assert server.app.state.sessions.history is not None
        assert "http://127.0.0.1:8210" in server.app.state.origins

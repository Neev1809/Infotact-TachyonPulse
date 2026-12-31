from types import SimpleNamespace

import pytest

from tachyonpulse.cli import main
from tachyonpulse.find import listeners, psutil


def test_listeners(monkeypatch, capsys):
    conn = SimpleNamespace(pid=12, status="LISTEN", laddr=SimpleNamespace(port=8204))
    monkeypatch.setattr(psutil, "net_connections", lambda kind: [conn, conn])
    child = SimpleNamespace(pid=13)
    parent = SimpleNamespace(children=lambda recursive: [child])
    monkeypatch.setattr(psutil, "Process", lambda pid: parent)
    assert main(["find", "--port", "8204"]) == 0
    assert capsys.readouterr().out.splitlines() == ["Listener PID 12", "  Child PID 13"]
    assert not list(listeners(8100))
    with pytest.raises(ValueError):
        list(listeners(65536))

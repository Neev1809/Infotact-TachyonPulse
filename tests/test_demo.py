"""Exercise the Windows demo prompt without starting services or elevating."""
import sys

import pytest

if sys.platform != "win32":
    pytest.skip("Windows console input", allow_module_level=True)

from scripts import demo


@pytest.mark.parametrize("answer", ["Y", "n"])
def test_watchdog_prompt_ignores_unrelated_keys(monkeypatch, answer):
    keys = iter(["\r", " ", "\xe0", "N", answer])
    monkeypatch.setattr(demo.msvcrt, "kbhit", lambda: True)
    monkeypatch.setattr(demo.msvcrt, "getwch", lambda: next(keys))
    monkeypatch.setattr(demo.time, "sleep", lambda _: None)
    assert demo.read_key(60, ("y", "n")) == answer.lower()


def test_timeout_and_any_key_shutdown(monkeypatch):
    assert demo.read_key(0, ("y", "n")) == ""
    monkeypatch.setattr(demo.msvcrt, "kbhit", lambda: True)
    monkeypatch.setattr(demo.msvcrt, "getwch", lambda: " ")
    assert demo.read_key(300) == " "

import json

import pytest

from tachyonpulse.blocker.ordered import consecutive, report_runs
from tachyonpulse.cli import main


def test_interruptions_and_timestamp_gaps():
    samples = {"stack": [1, 1, None, 1, 1, 2, 2], "time": [0, 1, 2, 3, 10, 11, 12]}
    assert list(consecutive(samples, 1)) == [(1, 2), (1, 1), (1, 1), (2, 2)]
    with pytest.raises(ValueError):
        list(consecutive({"stack": [0, 0], "time": [3, 2]}, 1))


def test_ordered_threshold(tmp_path, capsys):
    path = tmp_path / "samples.json"
    thread = {"samples": {"stack": [1]*50, "time": list(range(50))},
              "stackTable": {"prefix": [None, 0], "frame": [0, 1]},
              "frameTable": {"func": [0, 1], "line": [4, 0]},
              "funcTable": {"name": [0, 1], "fileName": [2, None]}}
    path.write_text(json.dumps({"meta": {"interval": 1}, "threads": [thread],
                                "shared": {"stringArray": ["BaseEventLoop._run_once", "time.sleep", "a.py"]}}))
    assert main(["blockers", "--input", str(path), "--blocker-threshold", "20ms"]) == 0
    assert "time.sleep" in capsys.readouterr().out
    report_runs(path, "100ms", True)
    assert "No qualifying" in capsys.readouterr().out
    path.write_text("run_forever;time.sleep 50")
    with pytest.raises(ValueError, match="Folded"):
        report_runs(path, "20ms", False)

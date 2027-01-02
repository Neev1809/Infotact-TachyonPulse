from pathlib import Path
from unittest.mock import patch

from tachyonpulse.blocker.detector import find_blockers
from tachyonpulse.cli import main
from tachyonpulse.server.live import Profiler


def test_real_task_rows():
    path = Path(__file__).parents[1] / "evidence" / "async-tasks.txt"
    rows = path.read_text(encoding="utf-8").splitlines()
    hits = find_blockers(rows, profile_only=True)
    assert [(h["task"], h["samples"]) for h in hits] == [("demo-block", 407), ("demo-report", 407)]
    assert all(h["basis"] == "hot leaf only" for h in hits)
    hit, = find_blockers(rows)
    assert hit["task"] == "demo-block" and hit["leaf_function"] == "time.sleep"


def test_attribution_prefers_last_task():
    hit, = find_blockers(["<task>:parent:0;<task>:Task-12:0;time.sleep 3"])
    assert hit["task"] == "Task-12"
    hit, = find_blockers(["run_forever;time.sleep 2"])
    assert "task" not in hit


def test_task_config(tmp_path):
    path = tmp_path / "options.toml"
    path.write_text("async_aware = true")
    with patch("tachyonpulse.cli.run_attach", return_value=0) as attach:
        assert main(["--config", str(path), "attach", "--pid", "21"]) == 0
        assert attach.call_args.args[-1] == ["--async-aware"]
    with patch("tachyonpulse.cli.run_dump", return_value=0) as dump:
        assert main(["dump", "--pid", "21", "--async-aware"]) == 0
        assert dump.call_args.kwargs["async_aware"]
    assert Profiler(21, async_aware=True).flags == ["--collapsed", "--async-aware"]

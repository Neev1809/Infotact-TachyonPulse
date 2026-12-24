import re

import pytest

from tachyonpulse.cli import main
from tachyonpulse.report import build_report


def test_summary_and_compare():
    rows = ["main;cpu 70", "main;io 30"]
    report = build_report(rows)
    assert "cpu" in report and "70.00%" in report and "100.00%" in report
    assert "<h2>Comparison" not in report
    compared = build_report(rows, compare=["main;cpu 71", "main;io 29"])
    assert "<h2>Comparison" in compared and "within noise" in compared
    assert "regression" in build_report(rows, compare=["main;cpu 100"])


def test_escaping_and_offline(tmp_path):
    path = tmp_path / "sample.txt"
    payload = "<script>alert(1)</script>"
    path.write_text(payload)
    path.with_suffix(".json").write_text("</script><!--")
    html = build_report([f"main;{payload} 6", "a;</script><!-- 2"], snapshot=path)
    assert payload not in html and "</script><!--" not in html
    assert "&lt;script&gt;alert(1)" in html and "&lt;/script&gt;&lt;!--" in html
    assert html.count("<script>") == html.count("</script>") == 1
    assert not re.search(r"https?://|@import|@font-face|(?:src|href)=", html, re.IGNORECASE)
    assert "default-src 'none'" in html and "@media print" in html


def test_bad_inputs(tmp_path):
    with pytest.raises(ValueError):
        build_report([])
    empty = tmp_path / "empty.txt"
    empty.touch()
    with pytest.raises(ValueError):
        build_report(empty)
    assert main(["report", "--input", str(tmp_path / "missing"), "--out", "unused"]) == 1
    assert main(["report", "--input", str(empty), "--out", str(empty)]) == 1

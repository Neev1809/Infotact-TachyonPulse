import pytest

from tachyonpulse.diff.engine import diff_profiles


@pytest.mark.parametrize("multiple", [1, 4])
def test_same_shares(multiple):
    result = diff_profiles(["a 50", "b 50"], [f"a {50*multiple}", f"b {50*multiple}"])
    assert not result.regressions and not result.improvements
    assert all(row["ratio"] == 1 for row in result.noise)
    assert result.tree["children"][0]["delta"] == 0


def test_regression():
    result = diff_profiles(["a 20", "b 80"], ["a 50", "b 50"])
    row, = result.regressions
    assert (row["name"], row["ratio"], row["delta_pct_points"]) == ("a", 2.5, 30)
    assert result.improvements[0]["name"] == "b"


def test_union():
    result = diff_profiles(["x 100"], ["y 80"])
    assert result.new[0]["ratio"] is None
    assert result.removed[0]["name"] == "x"
    assert [(c["before"], c["value"]) for c in result.tree["children"]] == [(100, 0), (0, 80)]


def test_cutoffs():
    a, b = ["a 1", "b 9"], ["a 6", "b 4"]
    result = diff_profiles(a, b)
    assert not result.regressions
    assert all(row["label"] == "within noise" for row in result.noise)
    assert not diff_profiles(a, b, 7, 50).regressions
    assert diff_profiles(a, b, 7, 49).regressions


def test_recursive_and_repeated():
    result = diff_profiles(["f;f;g 4", "f;f;g 6"], ["f 20"])
    f = next(row for row in result.inclusive if row["name"] == "f")
    assert f["before_samples"] == 10
    assert result.tree["children"][0]["after"] == 20


def test_empty_malformed():
    result = diff_profiles([], ["oops", "; 10", "x -1", "x 0"])
    assert result.before_total == result.after_total == 0
    assert not result.inclusive


def test_match_changed_filename_and_line():
    result = diff_profiles(["tid:1;a.py:score:3 1", "idle 99"],
                           ["tid:2;b.py:score:5 80", "idle 20"])
    assert result.regressions[0]["name"] == "score"
    assert not result.new and not result.removed


def test_offline_report(tmp_path):
    from tachyonpulse.cli import main

    a, b, out = [tmp_path / name for name in ("a", "b", "report.html")]
    assert main(["diff", str(a), str(b)]) == 1
    a.write_text("compute_score 10\n</script><script> 90")
    b.touch()
    assert main(["diff", str(a), str(b)]) == 1
    b.write_text("compute_score 80\n</script><script> 20")
    assert main(["diff", str(a), str(b), "--out", str(out)]) == 0
    html = out.read_text(encoding="utf-8")
    assert "compute_score" in html and "application/json" in html and "<svg" in html
    assert "https://" not in html and "</script><script>" not in html

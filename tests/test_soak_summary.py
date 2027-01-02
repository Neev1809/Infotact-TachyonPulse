from scripts.day22 import summary


def test_summary_preserves_worst_minute():
    keys = ["rss", "cpu", "sockets", "children", "db_bytes", "max_gap"]
    rows = [dict.fromkeys(keys, value) for value in (2, 7, 3)]
    assert summary(rows) == {key: [2, 4, 7] for key in keys}

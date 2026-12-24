from tachyonpulse.server.alerts import Alerts


def hit(percent=20, name="time.sleep"):
    return {"leaf_function": name, "stack": ["root", "loop", "call", "handler", name],
                "percent_of_total": percent}


def test_one_alert_then_clear():
    evaluator = Alerts()
    assert not evaluator.update([hit()], 1)
    first, = evaluator.update([hit()], 2)
    assert first["first_seen"] == 1 and first["state"] == "active"
    assert first["full_stack"][-1] == first["function"]
    assert evaluator.update([hit(30)], 3)[0]["id"] == first["id"]
    for stamp in (4, 5):
        assert evaluator.update([hit(19)], stamp)[0]["state"] == "active"
    row, = evaluator.update([], 6)
    assert row["state"] == "cleared" and row["last_seen"] == 3
    assert first["state"] == "active"


def test_noise():
    evaluator = Alerts()
    for index in range(8):
        assert not evaluator.update([hit(90)] if index % 2 else [], index)


def test_separate_paths():
    evaluator = Alerts(consecutive=1)
    assert len(evaluator.update([hit(), hit(name="cpu")], 1)) == 2


def test_custom_rules():
    evaluator = Alerts(70, 3, 1)
    for index, share in enumerate([69, 70, 71]):
        assert not evaluator.update([hit(share)], index)
    assert evaluator.update([hit(99)], 4)[0]["state"] == "active"
    assert evaluator.update([], 5)[0]["state"] == "cleared"

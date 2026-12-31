from tachyonpulse.blocker.detector import find_blockers

LOOP = "tid:35788;base_events.py:BaseEventLoop._run_once:2079;events.py:Handle._run:94"
SITE = "target_app.py:block:40"


def test_explicit_sleep_and_inferred_site():
    lines = [f"{LOOP};{SITE} 4", f"{LOOP};{SITE};time.sleep 2", f"{LOOP};{SITE} 2"]
    inferred, explicit = find_blockers(lines)
    assert inferred["leaf_function"] == explicit["leaf_function"] == "time.sleep"
    assert inferred["stack"] == LOOP.split(";") + [SITE]
    assert inferred["basis"] == "source line"
    assert explicit["basis"] == "explicit frame"
    assert inferred["samples"] == 6
    assert inferred["percent_of_total"] == 75
    assert find_blockers(lines, 75) == [inferred]


def test_task_attribution_without_thread_loop():
    task = "<task>:Task-24:0"
    result, = find_blockers([f"tid:12;{task};{SITE} 5"])
    assert result["attribution"] == task


def test_idle_async_sleep_and_worker_excluded():
    assert not find_blockers([
        "base_events.py:BaseEventLoop._run_once:2038;windows_events.py:IocpProactor._poll:781 169",
        "tid:123;threading.py:Thread.run:1161;target_app.py:cpu:54 17",
        "tid:123;threading.py:Thread.run:1161;target_app.py:busy_thread:69 59",
        f"{LOOP};target_app.py:thread_work:80;tasks.py:sleep:717 1",
    ])


def test_percentage_includes_idle_samples():
    hits = find_blockers([f"{LOOP};target_app.py:cpu:54 2",
                          f"{LOOP};decoder.py:JSONDecoder.raw_decode:374 3", "idle 5"])
    assert [h["percent_of_total"] for h in hits] == [30, 20]


def test_empty_and_malformed():
    assert find_blockers([]) == []
    assert find_blockers(["", "broken", f"{LOOP};;time.sleep 2", f"{LOOP};time.sleep -2"]) == []


def test_blind_hotspot_never_consults_source(monkeypatch):
    def refuse_read():
        raise AssertionError("Source consulted during blind analysis")

    monkeypatch.setattr("tachyonpulse.blocker.detector._sleep_sites", refuse_read)
    rows = [f"{LOOP};service.py:request:12;module.py:helper:23 99",
            f"{LOOP};service.py:request:12;time.sleep 1"]
    hot, explicit = find_blockers(rows, profile_only=True)
    assert hot["leaf_function"] == "module.py:helper:23"
    assert hot["basis"] == "hot leaf only"
    assert explicit["leaf_function"] == "time.sleep"
    assert explicit["stack"][-2] == "service.py:request:12"


def test_realistic_samples():
    from pathlib import Path

    def detect(name):
        path = Path(__file__).parent / "data" / "day20" / (name + ".folded")
        return find_blockers(path.read_text(encoding="utf-8").splitlines())

    assert detect("catalog")[0]["leaf_function"] == "JSONEncoder.iterencode"
    assert detect("aio")[0]["leaf_function"] == "score"
    assert detect("workers")[0]["leaf_function"] == "quote"
    assert not detect("pool")
    assert not detect("wsgi")
    assert not find_blockers([f"{LOOP};other.py:caller:12;app.py:score.<locals>.<genexpr>:12 200"])
    assert not find_blockers(["thread.py:worker:1;encoder.py:JSONEncoder.encode:202 500"])

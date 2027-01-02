"""Analyze consecutive stack observations in CPython Gecko exports."""
import json
import math
import re
from pathlib import PureWindowsPath

from tachyonpulse.blocker.detector import _classify


def stack_at(thread, strings, index):
    stacks, frames, funcs = (thread[k] for k in ("stackTable", "frameTable", "funcTable"))
    path = []
    while index is not None:
        if len(path) >= 512 or type(index) is not int or index < 0:
            raise ValueError("Invalid stack prefix or excessive depth")
        frame = stacks["frame"][index]
        func = frames["func"][frame]
        name = strings[funcs["name"][func]]
        file_id = funcs["fileName"][func]
        if file_id is not None:
            file = PureWindowsPath(strings[file_id]).name
            name = f"{file}:{name}:{frames['line'][frame] or 0}"
        path.append(name)
        index = stacks["prefix"][index]
    return tuple(reversed(path))


def consecutive(samples, interval):
    previous = last = None
    count = 0
    for index, stamp in zip(samples["stack"], samples["time"], strict=True):
        if not math.isfinite(stamp) or (last is not None and stamp < last):
            raise ValueError("Expected chronological samples")
        if last is None or index != previous or not 0 < stamp - last <= 2 * interval:
            if count and previous is not None:
                yield previous, count
            count = 0
        count += 1
        previous, last = index, stamp
    if count and previous is not None:
        yield previous, count


def runs(profile, threshold, profile_only):
    interval = profile["meta"]["interval"]
    if not math.isfinite(interval) or interval <= 0:
        raise ValueError("Expected a positive sampling interval")
    for thread in profile["threads"]:
        for index, count in consecutive(thread["samples"], interval):
            if count < 2 or count * interval < threshold:
                continue
            path = stack_at(thread, profile["shared"]["stringArray"], index)
            if not any("_run_once" in f or "run_forever" in f for f in path):
                continue
            match = _classify(path, profile_only)
            if match:
                label = match[0]
            elif (profile_only and any("Handle._run:" in f for f in path)
                  and not any(idle in path[-1] for idle in ("._poll:", ".select:", "tasks.py:sleep:"))):
                label = path[-1] + " (unconfirmed hot leaf)"
            else:
                continue
            yield label, count, interval


def report_runs(path, text, profile_only):
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?ms", text):
        raise ValueError("Expected a positive threshold such as 20ms")
    threshold = float(text[:-2])
    if threshold <= 0 or not math.isfinite(threshold):
        raise ValueError("Expected a positive finite threshold")
    try:
        profile = json.loads(path.read_text(encoding="utf-8-sig"))
        matches = list(runs(profile, threshold, profile_only))
    except (KeyError, IndexError, TypeError, OverflowError, AttributeError, RecursionError, ValueError) as exc:
        raise ValueError("Expected ordered CPython Gecko samples. Folded counts cannot measure runs.") from exc
    print("Nominal estimates only. Samples cannot prove uninterrupted blocking.")
    for label, count, interval in matches:
        print(f"{label}: at least {threshold:g} ms by estimate "
              f"({count*interval:.3f} ms estimated from {count} consecutive samples "
              f"at {interval:.6g} ms interval)")
    if not matches:
        print("No qualifying blocked stacks in observed loop frames.")
    return 0

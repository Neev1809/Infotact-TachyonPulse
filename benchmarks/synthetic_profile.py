"""Measure independent peak working sets on Windows with streaming folded rows."""
import json
import subprocess
import sys
import time

import psutil

from tachyonpulse.diff.engine import diff_profiles
from tachyonpulse.flamegraph import folded_to_tree


def rows(size, offset=0):
    pool = [f"tid:9;api.py:serve:2;worker{i % 32};item{i} 1" for i in range(4096)]
    for i in range(size):
        yield pool[(i + offset) % len(pool)]


def measure(kind, size):
    start = time.perf_counter()
    if kind == "aggregate":
        total = folded_to_tree(rows(size))["value"]
    else:
        result = diff_profiles(rows(size), rows(size, 119))
        assert result.before_total == size
        total = result.after_total
    assert total == size
    return {"operation": kind, "samples": size, "seconds": time.perf_counter()-start,
            "peak_bytes": psutil.Process().memory_info().peak_wset}


if __name__ == "__main__":
    if len(sys.argv) == 3:
        print(json.dumps(measure(sys.argv[1], int(sys.argv[2]))))
    else:
        for n in (100_000, 1_000_000, 5_000_000):
            for op in ("aggregate", "diff"):
                subprocess.run([sys.executable, "-m", "benchmarks.synthetic_profile", op, str(n)], check=True)

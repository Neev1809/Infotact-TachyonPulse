"""Identify likely synchronous work in task or event-loop stacks."""

import ast
from collections import Counter
from functools import cache
from pathlib import Path

from tachyonpulse.flamegraph import parse_folded


@cache
def _sleep_sites():
    # Do not open filenames supplied by a profile.
    source = Path(__file__).resolve().parents[2] / "simulator" / "target_app.py"
    if not source.is_file():
        return set()
    tree = ast.parse(source.read_text(encoding="utf-8"))
    return {f"target_app.py:{fn.name}:{call.lineno}"
            for fn in ast.walk(tree) if isinstance(fn, ast.AsyncFunctionDef)
            for call in ast.walk(fn) if isinstance(call, ast.Call)
            and ast.unparse(call.func) == "time.sleep"}


def _classify(stack):
    leaf = stack[-1]
    if leaf in _sleep_sites():
        return "time.sleep", "source line"
    if leaf == "time.sleep" or ":time.sleep:" in leaf or leaf.startswith("time.py:sleep:"):
        return "time.sleep", "explicit frame"
    if leaf.startswith(("target_app.py:cpu:", "target_app.py:cpu.<locals>.")):
        return leaf.split(":")[1], "CPU work"
    if leaf.startswith("decoder.py:JSONDecoder."):
        return leaf.split(":")[1], "JSON decode"
    return None


def find_blockers(folded_lines, threshold_pct=0.0):
    """Use built-in <task> attribution or a thread-loop fallback heuristic.

    These are candidate blockers, not measured stalls. Aggregate identical
    paths and filter by percent of all valid samples before rounding.
    """
    paths = Counter()
    for line in folded_lines:
        if parsed := parse_folded(line):
            stack, count = parsed
            paths[stack] += count

    total = paths.total()
    results = []
    for stack, count in paths.most_common():
        percent = 100 * count / total
        if percent < threshold_pct:
            break
        task = next((s for s in reversed(stack) if s.startswith("<task>")), None)
        if not task and not any("_run_once" in s or "run_forever" in s for s in stack):
            continue
        if match := _classify(stack):
            name, basis = match
            results.append(dict(leaf_function=name, stack=list(stack), samples=count,
                                percent_of_total=percent, attribution=task or "loop heuristic",
                                basis=basis))
    return results

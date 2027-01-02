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


def _classify(stack, profile_only):
    leaf = stack[-1]
    if not profile_only and leaf in _sleep_sites():
        return "time.sleep", "source line"
    if leaf == "time.sleep" or ":time.sleep:" in leaf or leaf.startswith("time.py:sleep:"):
        return "time.sleep", "explicit frame"
    if leaf.startswith(("target_app.py:cpu:", "target_app.py:cpu.<locals>.")):
        return leaf.split(":")[1], "CPU work"
    if leaf.startswith("decoder.py:JSONDecoder."):
        return leaf.split(":")[1], "JSON decode"
    if leaf.startswith(("encoder.py:JSONEncoder.encode:", "encoder.py:JSONEncoder.iterencode:")):
        return leaf.split(":")[1], "JSON encode"
    if ".<locals>.<genexpr>:" in leaf and len(stack) > 1:
        # Only label a generator sampled directly inside its owning function.
        # A generator running on a worker has already failed the loop check.
        owner = leaf.rsplit(".<locals>.<genexpr>:", 1)[0]
        if stack[-2].rsplit(":", 1)[0] == owner:
            return owner.rsplit(":", 1)[-1], "generator work (heuristic)"
    return None


def find_blockers(folded_lines, threshold_pct=0.0, *, profile_only=False):
    """Use built-in <task> attribution or a thread-loop fallback heuristic.

    These are candidate blockers, not measured stalls. Aggregate identical
    paths and filter by percent of all valid samples before rounding.
    In profile-only mode, never consult source. Report recurring callback
    leaves separately as unconfirmed hotspots, not identified sleep calls.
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
        match = _classify(stack, profile_only)
        if (profile_only and not match and percent >= 1
                and (task or any("Handle._run:" in frame for frame in stack))
                and not any(idle in stack[-1] for idle in ("._poll:", ".select:", "tasks.py:sleep:"))):
            match = stack[-1], "hot leaf only"
        if match:
            name, basis = match
            results.append({"leaf_function": name, "stack": list(stack), "samples": count,
                                **({"task": task.removeprefix("<task>:").removesuffix(":0")} if task else {}),
                                "percent_of_total": percent, "attribution": task or "loop heuristic",
                                "basis": basis})
    return results

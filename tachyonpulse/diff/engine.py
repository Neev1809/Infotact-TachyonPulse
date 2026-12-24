"""Compare two independent folded captures."""
from collections import Counter
from dataclasses import dataclass

from tachyonpulse.flamegraph import parse_folded


@dataclass
class DiffResult:
    before_total: int
    after_total: int
    regressions: list
    improvements: list
    new: list
    removed: list
    noise: list
    inclusive: list
    tree: dict


def _function(frame):
    # Python collapsed output uses filename:qualified_name:line.
    parts = frame.rsplit(":", 2)
    if len(parts) == 3 and parts[-1].isdecimal() and parts[0].endswith(".py"):
        return parts[1]
    return frame


def _profile(lines):
    stacks = Counter()
    for line in lines:
        parsed = parse_folded(line)
        if parsed:
            frames, count = parsed
            path = tuple(_function(f) for f in frames
                         if not (f.startswith("tid:") and f[4:].isdecimal()))
            if path:
                stacks[path] += count
    leaves, inclusive = Counter(), Counter()
    for path, count in stacks.items():
        leaves[path[-1]] += count
        for func in set(path):
            inclusive[func] += count
    return stacks, leaves, inclusive


def diff_profiles(before_lines, after_lines, min_samples=30, threshold=2.0) -> DiffResult:
    """Divide each count by its own capture total to compare percentage shares.

    Self counts only the leaf. Inclusive counts a function once per sample,
    even in recursion. Tree counts cover each path prefix. Delta is after
    minus before in percentage points. A significant change needs at least
    min_samples across both sides and strictly more than threshold points
    in either direction. This heuristic is not a statistical test. New and
    removed leaves keep their noise labels. Undefined ratios use JSON null.
    """
    if min_samples < 1 or not 0 <= threshold <= 100:
        raise ValueError("Use positive min_samples and threshold between 0 and 100")
    a, left, inc_a = _profile(before_lines)
    b, right, inc_b = _profile(after_lines)
    total_a, total_b = a.total(), b.total()

    def stats(name, x, y):
        before = 100 * x / (total_a or 1)
        after = 100 * y / (total_b or 1)
        numerator = y * (total_a or 1) - x * (total_b or 1)
        denominator = (total_a or 1) * (total_b or 1)
        delta = 100 * numerator / denominator
        significant = x + y >= min_samples and abs(delta) > threshold
        label = "within noise"
        if significant:
            label = "regression" if delta > 0 else "improvement"
        return {"name": name, "before_samples": x, "after_samples": y, "before_pct": before,
                    "after_pct": after, "delta_pct_points": delta, "significant": significant,
                    "ratio": after / before if before else None, "label": label}

    def rows(first, second):
        values = [stats(name, first[name], second[name]) for name in first.keys() | second.keys()]
        return sorted(values, key=lambda r: (-abs(r["delta_pct_points"]), r["name"]))

    result = DiffResult(total_a, total_b, [], [], [], [], [], rows(inc_a, inc_b), {})
    for row in rows(left, right):
        name = row["name"]
        if name not in inc_a:
            result.new.append(row)
        elif name not in inc_b:
            result.removed.append(row)
        elif not row["significant"]:
            result.noise.append(row)
        elif row["delta_pct_points"] > 0:
            result.regressions.append(row)
        else:
            result.improvements.append(row)

    # Preserve callers that never appear as a leaf in either capture.
    for row in result.inclusive:
        name = row["name"]
        if name in left or name in right:
            continue
        if name not in inc_a or name not in inc_b:
            group = result.new if name not in inc_a else result.removed
            group.append(dict(row, basis="inclusive"))
    for group in (result.new, result.removed):
        group.sort(key=lambda r: -abs(r["delta_pct_points"]))

    def node(name):
        return {"name": name, "before": 0, "after": 0, "children": {}}

    root = node("root")
    for side, stacks in (("before", a), ("after", b)):
        for path, count in stacks.items():
            current = root
            current[side] += count
            for name in path:
                current = current["children"].setdefault(name, node(name))
                current[side] += count

    pending = [root]
    while pending:
        current = pending.pop()
        row = stats(current["name"], current["before"], current["after"])
        current.update(value=current["after"], delta=row["delta_pct_points"],
                       significant=row["significant"], children=list(current["children"].values()))
        pending.extend(current["children"])
    result.tree = root
    return result

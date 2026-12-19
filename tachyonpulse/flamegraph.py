"""Convert collapsed profiler output to inclusive flamegraph nodes."""

from collections.abc import Iterable
from pathlib import Path


def parse_folded(line: str):
    """Return a normalized path and positive count, or None for invalid input."""
    fields = line.rsplit(None, 1)
    if len(fields) != 2 or not fields[1].isdecimal() or "\0" in line:
        return None
    frames = tuple(name.strip() for name in fields[0].split(";"))
    try:
        count = int(fields[1])
    except ValueError:
        return None
    if count and all(frames):
        return frames, count
    return None


def read_folded(path: Path) -> list[str]:
    """Require a folded text file at the CLI and API boundary."""
    message = "Expected folded text (stack count). Capture using --format collapsed --out FILE."
    try:
        rows = [line for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    except UnicodeError as exc:
        raise ValueError(message) from exc
    if not rows or not all(parse_folded(row) for row in rows):
        raise ValueError(message)
    return rows


def folded_to_tree(lines: Iterable[str]) -> dict:
    """Merge semicolon-separated paths in input order under a synthetic root.

    Skip rows missing a frame or a positive decimal count. Frame names may
    contain spaces. Samples ending at an internal node count toward that node
    and its ancestors only.
    """
    root = {"name": "root", "value": 0, "children": []}
    # Index each parent's children separately, keeping the output JSON-ready.
    children = {}
    for line in lines:
        parsed = parse_folded(line)
        if parsed is None:
            continue
        frames, count = parsed
        node = root
        node["value"] += count
        for name in frames:
            siblings = children.setdefault(id(node), {})
            if name not in siblings:
                child = {"name": name, "value": 0, "children": []}
                siblings[name] = child
                node["children"].append(child)
            node = siblings[name]
            node["value"] += count
    return root
